# Cybersecurity and security research intelligence (requirements 32–50)

## 32. Scope and open-world support
Cybersecurity is a first-class domain spanning authorized penetration testing, ethical hacking, red, blue and purple teams, CTF/labs, security research, reverse engineering, forensics, incident response, SOC, threat hunting, detection engineering, hardening, secure development, vulnerability analysis, networking, cryptography, OS/kernel, hardware/firmware, embedded, IoT, cloud, mobile, identity and other existing or emerging specializations. No fixed exhaustive tool or discipline list. Use the universal open-world taxonomy, preserve unfamiliar educational evidence, and route by structure and semantics. Keep dual-use/sensitive operational artifacts under explicit review and export governance; distinguish educational and defensive content from harmful operational material.

## 33. Content recognition
Multi-label scene/frame/region/record recognition for terminals, source/configuration, tool interfaces, protocols/HTTP, packet representations, hex/binary, assembly/decompiled pseudocode, debugger/register/stack/heap representations, security events/logs/alerts, detection rules, indicators, advisories, cryptographic notation, network/security architecture diagrams, threat models, forensic timelines, findings and remediation. Unusual symbols and encoded-looking text are not by themselves noise.

## 34. Interface recognition
Extensible tool/layout profiles; illustrative targets include Wireshark/tcpdump, Burp Suite/ZAP, browser devtools, Ghidra/IDA/Binary Ninja/radare2, GDB/LLDB/WinDbg, hex editors, Splunk/Elastic/Wazuh/Sentinel, Volatility, Zeek/Suricata/Snort, YARA/Sigma, virtual machines, containers and laboratory environments. Recognize unseen interfaces using general layout and structural recognition. Do not require installing the depicted tools; never operate them on the user's behalf as part of extraction.

## 35. Independent windows and environments
Track multiple panes, terminals, tmux, local/remote contexts, VM consoles, editors, browsers, packet/log viewers, debuggers and diagrams using persistent IDs and independent temporal histories. Record evidenced OS/shell/application/session/working directory/context; redact sensitive identifiers. Never merge unrelated sessions or invent context.

## 36. Protocol evidence
Extract visible packet tables, protocol header trees, fields, timestamps, HTTP request/response structures, network relationships and educational diagrams. Generic protocol adapters rather than exhaustive lists. Preserve field hierarchy, exact visible values when allowed and source evidence; export structured records, tables and crops. No fabricated PCAPs or missing bytes. Redact secrets, tokens, cookies, personal and sensitive infrastructure identifiers; enforce restricted-data policies.

## 37. Binary/hex recognition
For authorized educational and defensive evidence, preserve hex/ASCII column alignment, offsets, byte boundaries, addresses, register values, executable-format structures, memory maps and meaningful whitespace. Specialized character confidence and validation; no natural-language spell correction, guessed bytes or execution of decoded content.

## 38. Assembly and reverse engineering
Recognize architecture and syntax when evidenced (x86, ARM, RISC-V, etc.), disassembly, decompiled pseudocode, symbols, instructions and visual control-flow/call graphs. Preserve exact ordering and distinguish decompiled approximations from source code. Mark uncertainty, missing evidence and sensitive operational content. Never execute, infer missing instructions or generate new exploit material.

## 39. Defensive logs and detection rules
Parse supported Windows/Linux/system, authentication, firewall, DNS, HTTP, endpoint, cloud audit, flow and IDS/IPS log structures. Recognize Sigma, YARA, Suricata/Snort, SPL, KQL and other query/rule formats with syntax-aware validation. Preserve temporal differences, event-alert-rule relationships, investigation results, false positives and remediation. Deduplicate repetitive output without losing evidence.

## 40. Temporal evidence
Represent observed state changes, command-output relationships, requests/responses, debugger states, event-alert relationships, detection validation, forensic evidence and remediation as source-grounded sequences subject to governance. Distinguish statements, observed evidence, tool reports, hypotheses, confirmed findings, failed experiments and recommendations. Remove progress/waiting/redundant output only if meaningful state is preserved.

## 41. Security diagrams
Topology, trust boundaries, zones, identity/authentication/authorization, cryptographic protocols, certificates, memory layout, OS/container protection, cloud architecture, threat models, incident timelines and controls. Clean crops and derived SVG/Mermaid/GraphML/JSON/node-edge records where feasible; preserve evidence and uncertainty.

## 42. Cryptographic education
Preserve algorithms, equations, hashes, signatures, key exchange, PKI, random generation and public educational test vectors. Distinguish actual secrets from public examples; redact secrets. Never execute extracted code.

## 43. Domain profiles
Configurable profiles for cybersecurity and its subdomains, including red/blue/purple, network, web, binary, forensic, detection, cloud, crypto and arbitrary discovered domains. Each profile specifies categories, OCR, sampling, region strategies, reconstruction, deduplication, scoring weights, schema, privacy and export rules. Generic fallback and user-defined profiles are mandatory.

## 44. Noise removal
Remove unrelated hacker-themed animations, fake screens, decorative skulls/Matrix-style backgrounds, promotional footage, webcams, logos, wallpaper, irrelevant tabs/taskbars, subscriptions, repetitive tool banners and idle progress. Preserve meaningful ASCII diagrams, changing registers/logs, hex and technical dashboards. Distinguish broken code that illustrates a concept from OCR corruption. Use semantic and temporal context rather than superficial patterns.

## 45. Schema
Extend universal records with evidenced security domain/subdomain, tool/version, OS/architecture, lab/authorization context, language/protocol/technology, CVE/CWE/ATT&CK/control references, observations, rules/events/artifacts, remediation, evidence, uncertainty, sensitivity, redaction and governance status. Do not fabricate identifiers, tool versions, technique mappings or findings.

## 46. Governance
Differentiate public education, authorized lab/research, defensive material, synthetic fixtures, real incident information, sensitive operations, unknown authorization and restricted content. Credentials, private keys, tokens, cookies, PII and sensitive infrastructure detection; configurable redaction, quarantine, access control, review and export enforcement. Do not reject all legitimate security research based on keywords; do not export restricted operational content into unrestricted datasets. Treat extracted content as inert; never execute commands, deploy binaries or connect to described systems. No generation of new harmful operational instructions.

## 47. Reference taxonomy
Optional versioned offline snapshots of MITRE ATT&CK/D3FEND/CWE, CVE, NIST, OWASP, security frameworks, protocols, language/CPU specifications. Record versions/dates; externally retrieved information separate from original evidence.

## 48. Review UI
Synchronized multi-window/terminal, assembly/hex/memory, protocol/HTTP, logs, rules, timelines and topology viewers. Sensitive-data inspection, redaction preview, governance editor and quarantine. Navigate to exact source timestamps/regions; compare original, raw OCR, reconstructed, normalized, suggestions and approved representations.

## 49. QA
Authorized synthetic or licensed fixtures for multiple terminals, scrolling output, protocol tables, disassembly, hex, debugger state, dashboards, rules, forensic timelines, diagrams, crypto notation, fake test credentials and mixed visual noise. Measure exact character/field accuracy, command-output association, window separation, log/temporal alignment, rule preservation, diagram quality, destructive rejection, secret detection/leakage and governance compliance.

## 50. Acceptance
Given an authorized security course with multiple tools and mixed modalities, detect useful educational evidence, remove noise, maintain independent sessions, reconstruct accurate structures and preserve provenance/uncertainty, deduplicate, apply sensitivity/rights gates and produce reproducible validated datasets. Integrate with shared engine, GUI, CLI, plugins, validation and exports rather than a keyword-only filter.
