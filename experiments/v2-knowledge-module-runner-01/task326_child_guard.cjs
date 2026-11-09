'use strict';
// Inherited by the unchanged registered Node probe. No model/provider capability.
const net = require('node:net');
const fs = require('node:fs');
const original = net.Socket.prototype.connect;
function denied(code) {
  fs.appendFileSync(process.env.LH_HISTORICAL_AUDIT + '.node-' + process.pid, JSON.stringify({code}) + '\n');
  throw new Error('HISTORICAL-DATA BLOCKED: ' + code);
}
function ports() {
  const relay = new URL(process.env.TYPESAFE_BASE_URL);
  if (relay.hostname !== '127.0.0.1' || relay.protocol !== 'http:') denied('foreign-relay');
  return new Set([Number(relay.port), Number(process.env.LH_HISTORICAL_PG_PORT)]);
}
net.Socket.prototype.connect = function(...args) {
  let first = args[0];
  if (Array.isArray(first)) first = first[0];
  let host, port;
  if (first && typeof first === 'object') { host = first.host || first.hostname || 'localhost'; port = first.port; }
  else { port = first; host = typeof args[1] === 'string' ? args[1] : 'localhost'; }
  if (host !== '127.0.0.1' || !ports().has(Number(port))) denied('external-socket-forbidden');
  return original.apply(this, args);
};
const fetch = globalThis.fetch;
globalThis.fetch = function(input, options) {
  const u = new URL(typeof input === 'string' || input instanceof URL ? input : input.url);
  const base = new URL(process.env.TYPESAFE_BASE_URL);
  const method = options?.method || input?.method || 'GET';
  if (u.origin !== base.origin || !['/v1/systemone', '/v1/embeddings'].includes(u.pathname) || u.search || method !== 'POST') denied('foreign-http-endpoint');
  return fetch(input, options);
};
const http = require('node:http');
const request = http.request;
http.request = function(...args) {
  const first = args[0];
  const opts = typeof first === 'string' || first instanceof URL ? new URL(first) : first;
  const base = new URL(process.env.TYPESAFE_BASE_URL);
  const path = opts.path || opts.pathname || '/';
  if ((opts.hostname || opts.host) !== '127.0.0.1' || Number(opts.port) !== Number(base.port) || !['/v1/systemone','/v1/embeddings'].includes(path)) denied('foreign-http-endpoint');
  return request.apply(this, args);
};
require('node:https').request = () => denied('https-forbidden');
require('node:https').get = () => denied('https-forbidden');
const dns = require('node:dns');
const lookup = dns.lookup;
dns.lookup = function(host, ...args) {
  if (host !== '127.0.0.1') denied('external-dns-forbidden');
  return lookup.call(this, host, ...args);
};
for (const name of Object.keys(dns)) {
  if (name.startsWith('resolve') || name === 'reverse') dns[name] = () => denied('external-dns-forbidden');
}
for (const name of Object.keys(dns.promises)) {
  dns.promises[name] = async () => denied('external-dns-forbidden');
}
require('node:dgram').createSocket = () => denied('datagram-forbidden');
