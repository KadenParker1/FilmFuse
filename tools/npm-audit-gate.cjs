#!/usr/bin/env node
// CI gate: fail on any high/critical advisory in client production deps that is not explicitly
// accepted. Every accepted ID must have a row (with its risk assessment) in client/SECURITY-AUDIT.md.
// Usage (from client/): npm audit --omit=dev --json | node ../tools/npm-audit-gate.cjs
const ACCEPTED = new Map([
  ['GHSA-vfj7-8cjw-p6xm', 'braces via @expo/cli/Metro - build-time only, no fixed release'],
  ['GHSA-mrhx-c7xc-m3w5', 'zod 3 via @expo/cli - dev CLI only, fix is zod 4 which @expo/cli 58 does not allow'],
  ['GHSA-ghv9-86vm-4v8m', 'cross-spawn 7.0.6 - Windows-only, build/test tooling; fix 7.1.x is days old, adopt after 2026-12-12'],
  ['GHSA-m6qr-m48x-3xhh', 'cross-spawn 7.0.6 - Windows-only, build/test tooling; same fix and date as GHSA-ghv9-86vm-4v8m'],
  ['GHSA-w3gc-668g-rf8f', 'cross-spawn 7.0.6 - Windows-only, build/test tooling; fixed in 7.1.1, same date as GHSA-ghv9-86vm-4v8m'],
]);

let input = '';
process.stdin.on('data', (c) => (input += c));
process.stdin.on('end', () => {
  const report = JSON.parse(input || '{}');
  const advisories = Object.values(report.vulnerabilities ?? {})
    .flatMap((pkg) => pkg.via)
    .filter((via) => typeof via === 'object' && ['high', 'critical'].includes(via.severity));
  const unaccepted = new Map();
  for (const a of advisories) {
    const id = String(a.url ?? '').split('/').pop();
    if (!ACCEPTED.has(id)) unaccepted.set(id, `${a.severity} ${a.name}: ${a.title} (${a.url})`);
  }
  if (unaccepted.size) {
    console.error('Unaccepted high/critical advisories in production dependencies:');
    for (const line of unaccepted.values()) console.error('  - ' + line);
    console.error('Fix them, or document and accept them in client/SECURITY-AUDIT.md and tools/npm-audit-gate.cjs.');
    process.exit(1);
  }
  console.log(`npm audit gate: OK (${advisories.length} high/critical findings, all accepted)`);
});
