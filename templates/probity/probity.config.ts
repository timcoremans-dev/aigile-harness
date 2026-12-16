import { defineConfig, enforceTdd, forbidContentPattern, forbidCommandPattern, type Rule } from '@nizos/probity'

// Tamper protection: gate configuration is human-owned.
const protectedPaths = [/\/\.github\//, /\/\.claude\/(settings|hooks)/, /\/\.pre-commit-config\.yaml$/, /\/pyproject\.toml$/, /\/probity\.config\.ts$/]
const protectGates: Rule = (action) => {
  if (action.kind === 'write' && protectedPaths.some((p) => p.test(action.path)))
    return { kind: 'violation', reason: 'AIgile Harness: gate configuration is human-owned. Propose the change to the human instead of editing it.' }
  // Only writes that target a protected path: reading one (cat, grep, 2>/dev/null) stays allowed.
  const gatePath = String.raw`(\.github\/|\.pre-commit-config|probity\.config|pyproject\.toml)`
  const shellWrite = new RegExp(String.raw`(>>?\s*\S*${gatePath}|\b(sed\s+-i|tee|mv|rm|cp|truncate|chmod)\b[^|;&]*${gatePath})`)
  if (action.kind === 'command' && shellWrite.test(action.command))
    return { kind: 'violation', reason: 'AIgile Harness: no shell edits to gate configuration.' }
  return { kind: 'pass' }
}

export default defineConfig({
  rules: [
    protectGates,
    // enforceTdd only judges Write and Edit, so shell writes into src/ must be blocked (live test, spike 0001).
    forbidCommandPattern({ match: /(sed\s+-i|perl\s+-pi|tee\s+\S*src\/|>\s*\S*src\/|cp\s.*\ssrc\/|mv\s.*\ssrc\/|open\(\s*['"]\S*src\/[^'"]*['"]\s*,\s*['"][wa])/, reason: 'AIgile Harness: edit production code with the edit tools, so the TDD gate sees it.' }),
    {
      files: ['src/**', 'tests/**'],
      rules: [
        forbidContentPattern({ match: /#\s*(noqa|type:\s*ignore)(?![^\n]*reason:)/, reason: 'AIgile Harness: a suppression needs "reason: ..." on the same line.' }),
        forbidContentPattern({ match: /@pytest\.mark\.(skip|xfail)\((?![^)]*reason=)/, reason: 'AIgile Harness: skip/xfail needs reason=...' }),
      ],
    },
    { files: ['src/**'], rules: [enforceTdd()] },
  ],
})
