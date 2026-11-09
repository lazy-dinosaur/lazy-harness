"""Owned Task314 PG handles. Trusted same-UID HOST, not a Python sandbox."""
from contextlib import contextmanager
import re
import time


def _sql_text(query, raw):
    if hasattr(query, 'as_string'): query = query.as_string(raw)
    if isinstance(query, bytes): query = query.decode('utf-8')
    if not isinstance(query, str): raise ValueError('reviewed SQL text required')
    text=re.sub(r"'(?:''|[^'])*'|\"(?:\"\"|[^\"])*\"|\$([A-Za-z_0-9]*)\$.*?\$\1\$|--[^\n]*|/\*.*?\*/", ' ', query, flags=re.S)
    if '/*' in text or '*/' in text: raise ValueError('nested/unparsed SQL comment; HOLD')
    return text


class GuardedConnection:
    """Normal commit routes share one guard; underscored raw storage is trusted.

    Unsupported public 2PC/native/pipeline routes fail closed, not a sandbox claim.
    """
    def __init__(self, raw, authority, transaction_snapshot, *, lock_only=False):
        self._raw=raw; self._authority=authority; self._snapshot=transaction_snapshot; self._lock_only=lock_only
        if lock_only: raw.autocommit=True
        elif authority.active is None:
            with raw.cursor() as cur: cur.execute('set transaction read only')

    def _before_commit(self, *, rollback=True):
        try:
            a=self._authority; a._dependencies()
            if time.time()>=a.write_end: raise ValueError('current write permit expired BEFORE PG commit')
            if not self._lock_only:
                state=self._snapshot(self._raw)
                if a.active is not None: a.validate_delta(a.active,a.before,state)
                elif state!=a.before: raise ValueError('no active effect; transaction changed planned state')
            a.check()
        except BaseException:
            if rollback:
                try: self._raw.rollback()
                except Exception: pass  # native transaction CM owns its rollback
            raise

    def _sql(self, query):
        self._authority.check(); text=_sql_text(query,self._raw)
        if self._lock_only:
            allowed=('select host_id from knowledge.work_unit where work_unit_id=%s',
                     'select pg_advisory_lock(hashtextextended(%s,0))',
                     'select pg_advisory_unlock(hashtextextended(%s,0))')
            if ' '.join(text.lower().split()) not in allowed: raise ValueError('direct driver is advisory-lock/read only')
        for statement in text.split(';'):
            if re.match(r'\s*(commit|end|rollback|abort|begin|start|savepoint|release|prepare|execute|do|call)\b',statement,re.I):
                raise ValueError('SQL control egress forbidden; use guarded API')
            if re.match(r'\s*(set|reset)\b.*\b(autocommit|transaction|default_transaction_read_only|session)\b',statement,re.I|re.S):
                raise ValueError('callback transaction settings forbidden')

    def __getattr__(self,name):
        if name in ('pgconn','pipeline','copy','cancel_safe') or name.startswith('tpc_'): raise ValueError('unsupported PG egress '+name)
        value=getattr(self._raw,name)
        if callable(value): raise ValueError('unreviewed PG connection method '+name)
        return value

    @property
    def autocommit(self): return self._raw.autocommit
    @autocommit.setter
    def autocommit(self,value):
        if self._lock_only and value is True: return
        raise ValueError('callback autocommit mutation forbidden')
    def set_autocommit(self,value): self.autocommit=value
    def cursor(self,*args,**kwargs): return GuardedCursor(self._raw.cursor(*args,**kwargs),self)
    def execute(self,query,params=None,**kwargs):
        self._sql(query)
        return GuardedCursor(self._raw.execute(query,params,**kwargs),self)
    def commit(self):
        self._before_commit()
        return self._raw.commit()
    def rollback(self): return self._raw.rollback()
    def close(self): return self._raw.close()
    def __enter__(self):
        self._raw.__enter__()
        return self
    def __exit__(self,kind,value,tb):
        if kind is None:
            try: self._before_commit()
            except BaseException:
                import sys
                self._raw.__exit__(*sys.exc_info())
                raise
        return self._raw.__exit__(kind,value,tb)
    def transaction(self,*args,**kwargs): return GuardedTransaction(self._raw.transaction(*args,**kwargs),self)


class GuardedCursor:
    def __init__(self,raw,connection): self._raw=raw; self.connection=connection
    def __getattr__(self,name):
        if name in ('copy','stream'): raise ValueError('unsupported cursor copy/stream')
        value=getattr(self._raw,name)
        if callable(value) and name not in ('fetchone','fetchmany','fetchall','nextset','close','scroll','setinputsizes','setoutputsize'):
            raise ValueError('unreviewed PG cursor method '+name)
        return value
    def execute(self,query,params=None,**kwargs):
        self.connection._sql(query); value=self._raw.execute(query,params,**kwargs)
        return self if value is self._raw else value  # psycopg3 self / psycopg2 None
    def executemany(self,query,params,**kwargs):
        self.connection._sql(query); value=self._raw.executemany(query,params,**kwargs)
        return self if value is self._raw else value
    def __iter__(self): return self
    def __next__(self): return next(self._raw)
    def __enter__(self):
        self._raw.__enter__()
        return self
    def __exit__(self,*args): return self._raw.__exit__(*args)


class GuardedTransaction:
    def __init__(self,raw,connection): self._raw=raw; self.connection=connection
    def __getattr__(self,name):
        value=getattr(self._raw,name)
        if callable(value): raise ValueError('unreviewed PG transaction method '+name)
        return value
    def __enter__(self):
        self._raw.__enter__()
        return self
    def __exit__(self,kind,value,tb):
        if kind is None and not self._raw.force_rollback:
            try: self.connection._before_commit(rollback=False)
            except BaseException:
                import sys
                self._raw.__exit__(*sys.exc_info())
                raise
        return self._raw.__exit__(kind,value,tb)


def guarded_driver_connect(raw_connect,dsn,authority,transaction_snapshot,*,owned_dsn,lock_only=False):
    # Current fresh owned_pg identity, never a historical port; before raw connect.
    if not isinstance(dsn,str) or dsn!=owned_dsn: raise ValueError('foreign DSN; current owned PG required')
    authority.check()
    return GuardedConnection(raw_connect(dsn),authority,transaction_snapshot,lock_only=lock_only)


@contextmanager
def guarded_connect(raw_connect,dsn,authority,transaction_snapshot,*,owned_dsn):
    if not isinstance(dsn,str) or dsn!=owned_dsn: raise ValueError('foreign DSN; current owned PG required')
    authority.check()
    with raw_connect(dsn) as raw:
        conn=GuardedConnection(raw,authority,transaction_snapshot)
        yield conn
        conn._before_commit()  # outer actual CM commits only AFTER validation
