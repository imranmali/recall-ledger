# Owner decisions

| Decide by | Question | Proposed starting answer | What changes if the answer differs? |
|---|---|---|---|
| First implementation | Who will use it twice a week, and what repeated task will they stop doing? | Imran resumes one project in Codex and a second MCP client without restating the latest decision | A team-first buyer moves sharing and offboarding forward |
| First implementation | Would the existing Second Brain deployment already solve that task? | Run the same ten real, redacted questions against it and record failure reasons | If it succeeds and independent ownership has little value, use or extend upstream |
| First implementation | Does offline mean a laptop-hosted service or an offline replica on every device? | Laptop or private server as one authority | Per-device editing needs encryption, conflict resolution and sync ADRs |
| First implementation | Which second client must work, and how will it reach the host? | Pilot a desktop MCP client alongside Codex, verify transport and authentication in both | A hosted client may require a reachable HTTPS endpoint |
| Before indexing | Can any provider receive memory text, and what are the RAM and monthly spend ceilings? | Local inference until the owner opts in and sets numeric budgets | Hardware limits may favor a smaller model or lexical-only pilot |
| Before indexing | Which language directions and identifiers matter most? | English and German with exact issue keys and versions | Extend the labeled corpus before optimizing |
| Before teams | Who owns a shared memory after its author leaves? May an admin unshare it? | Preserve shared attribution, freeze ownership transfer pending an explicit policy | Changes deletion, unshare, transfer and export rules |
| Before connectors | Which source has enough recurring value to justify collection? | Pick one after observing a week of manual captures | Broad email/calendar imports increase redaction and retention work |
| Before release | How long should trash and backups retain deleted material? | Owner chooses separate recovery and backup windows. Document restore-time suppression | Short windows reduce recovery options and simplify expiry |
| Before distribution | Should original work be private, MIT, or distributed under another license? | Public planning repository. Choose an outgoing license before inviting code reuse | Distribution changes notice packaging and contributor guidance |
