# Architect Engine - Codebase Organization

## 📁 Directory Structure

```
architect-engine/
├── app/
│   ├── api/                          # API Layer (10 routers)
│   │   ├── alerts.py                 # Duress alerts
│   │   ├── god_mode.py               # Admin Level 4 commands
│   │   ├── incubator_routes.py       # CEO task queue
│   │   ├── bharat_routes.py          # Bharat Protocol (Netra, Dharma, Chanakya)
│   │   ├── architect_routes.py       # Architect findings & prompts
│   │   ├── streams.py                # Real-time SSE
│   │   ├── multimodal.py             # Screenshot/video/audio upload
│   │   ├── ceo_routes.py             # Level 2100 CEO governance
│   │   ├── c_suite_routes.py         # C-suite reports & coordination
│   │   └── auto_coder_routes.py      # Autonomous code writing
│   │
│   ├── brain/                        # Intelligence Layer
│   │   ├── c_suite/                  # Executive Agents (8 agents)
│   │   │   ├── ceo/                  # CEO (Orchestrator)
│   │   │   │   └── orchestrator.py   # Multi-agent coordination
│   │   │   ├── cfo/                  # CFO (Financial)
│   │   │   │   └── cfo.py            # Financial planning, reporting
│   │   │   ├── cto/                  # CTO (Technical)
│   │   │   │   └── cto.py            # Tech infrastructure, agent health
│   │   │   ├── coo/                  # COO (Operations)
│   │   │   │   └── coo.py            # Day-to-day operations
│   │   │   ├── cmo/                  # CMO (Marketing)
│   │   │   │   └── cmo.py            # Growth, competitors, experiments
│   │   │   ├── clo/                  # CLO (Legal)
│   │   │   │   └── clo.py            # Compliance, legal risk
│   │   │   ├── cso/                  # CSO (Strategy)
│   │   │   │   └── cso.py            # Long-term planning, forecasting
│   │   │   ├── chro/                 # CHRO (HR)
│   │   │   │   └── chro.py           # Driver satisfaction, retention
│   │   │   ├── cdo/                  # CDO (Data)
│   │   │   │   └── cdo.py            # Analytics, data quality
│   │   │   └── edge_case_handler.py  # Shared edge case utilities
│   │   │
│   │   ├── bharat_protocol/          # Bharat Protocol Modules
│   │   │   ├── netra.py              # Competitor discovery (legacy)
│   │   │   ├── horizon.py            # Horizon Scanner (rational)
│   │   │   ├── dharma.py             # Cultural values (legacy)
│   │   │   ├── alignment.py          # Cultural Alignment Engine (rational)
│   │   │   └── chanakya.py           # Game Theorist
│   │   │
│   │   ├── invisible_hand/           # Behavioral Economics
│   │   │   ├── resonance.py          # Profit elasticity (HARVEST/HEAL)
│   │   │   ├── nudge_director.py     # Moral framing (Hero Mode, Green Option)
│   │   │   └── shadow_lab.py         # A/B testing (5% dark pool)
│   │   │
│   │   ├── governance/               # Governance & Compliance
│   │   │   ├── strategic_ceo.py      # 2-year planning, chairman approval
│   │   │   ├── compliance_engine.py  # Auto-compliance fixes
│   │   │   ├── auditor.py            # External verification
│   │   │   └── agent_health_monitor.py # Agent updates & security
│   │   │
│   │   ├── intelligence/             # Intelligence & Analysis
│   │   │   ├── prescience.py         # Timeline prediction (ABM)
│   │   │   ├── evaluator.py          # Bicameral suggestion protocol
│   │   │   └── incubator.py          # CEO task queue (15 tasks)
│   │   │
│   │   ├── communication/            # Communication Layer
│   │   │   └── founder_persona.py    # Conversational AI (friend mode)
│   │   │
│   │   └── auto_coder.py             # Autonomous code writing
│   │
│   ├── core/                         # Core Configuration
│   │   ├── constitution.yaml         # Immutable governance rules
│   │   ├── lawyer.py                 # Constitution parser
│   │   ├── config.py                 # Environment configuration
│   │   └── succession.py             # Dynasty management (disabled)
│   │
│   ├── services/                     # Services Layer
│   │   ├── forge.py                  # Code deployment engine
│   │   ├── gatekeeper.py             # OTP verification
│   │   ├── codex.py                  # AI code generation
│   │   ├── log_intelligence.py       # Log analysis & gap detection
│   │   └── zero_downtime_deployer.py # Hot-reload deployment
│   │
│   ├── security/                     # Security Layer
│   │   ├── sanitizer.py              # Data sanitization (prevent leaks)
│   │   ├── intel_guard.py            # Competitive intelligence protection
│   │   ├── constitutional_guard.py   # Constitutional enforcement
│   │   ├── redis_manager.py          # Connection pooling
│   │   └── anti_fingerprint.py       # Anti-fingerprinting service
│   │
│   ├── monitors/                     # Monitoring Services
│   │   ├── oculus.py                 # Runtime error monitoring
│   │   └── tax_oculus.py             # Tax compliance monitoring
│   │
│   └── main.py                       # FastAPI application entry point
│
├── docs/                             # Documentation
│   ├── C_SUITE_ARCHITECTURE.md       # Organizational design
│   ├── BHARAT_PROTOCOL.md            # Cultural sensitivity system
│   ├── LEVEL_2100_CEO.md             # Strategic governance
│   ├── AUDITOR_AND_EDGE_CASES.md     # Verification & edge cases
│   ├── SECURITY_AUDIT.md             # Security vulnerabilities & fixes
│   ├── DEPLOYMENT_COMPLETE.md        # Deployment guide
│   └── SECURITY_AND_INCUBATOR.md     # OTP security & CEO tasks
│
├── data/                             # Persistent Data
│   ├── financial_reports.json        # CFO reports
│   ├── strategic_plans.json          # CSO plans
│   ├── compliance_rules.json         # CLO compliance tracking
│   ├── auto_code_fixes.json          # AutoCoder history
│   ├── known_competitors.json        # Netra competitor database
│   ├── cultural_calendar.json        # Dharma event calendar
│   └── incubator_queue.json          # CEO task queue
│
└── tests/                            # Test Suite (to be created)
    ├── test_auto_coder.py            # Auto-coding tests
    ├── test_c_suite.py               # C-suite agent tests
    └── test_zero_downtime.py         # Deployment tests
```

---

## 🎯 Module Organization by Responsibility

### API Layer (app/api/)
**Purpose**: External interface for admin panel and integrations

**Routers**:
1. `god_mode.py` - Admin Level 4 commands, OTP verification
2. `c_suite_routes.py` - C-suite reports (CFO, CTO, COO, etc.)
3. `auto_coder_routes.py` - Autonomous code writing
4. `streams.py` - Real-time SSE communication
5. `multimodal.py` - Multimodal input (screenshots/video/audio)
6. `architect_routes.py` - Findings, prompts, resonance
7. `bharat_routes.py` - Bharat Protocol (cultural sensitivity)
8. `incubator_routes.py` - CEO task queue
9. `ceo_routes.py` - Strategic planning, chairman approval
10. `alerts.py` - Duress alerts

---

### Brain Layer (app/brain/)

#### C-Suite (app/brain/c_suite/)
**Purpose**: Executive agents with specialized domain expertise

**Agents**:
- `orchestrator.py` - CEO coordination layer
- `cfo.py` - Financial planning & reporting
- `cto.py` - Technical infrastructure
- `coo.py` - Operations management
- `cmo.py` - Marketing & growth
- `clo.py` - Legal & compliance
- `cso.py` - Strategic planning
- `chro.py` - People management
- `cdo.py` - Data & analytics

#### Bharat Protocol (app/brain/bharat_protocol/)
**Purpose**: Cultural sensitivity and market intelligence

**Modules**:
- `netra.py` / `horizon.py` - Competitor discovery
- `dharma.py` / `alignment.py` - Cultural alignment
- `chanakya.py` - Game theory & strategy

#### Invisible Hand (app/brain/invisible_hand/)
**Purpose**: Behavioral economics & profit optimization

**Modules**:
- `resonance.py` - Profit elasticity (HARVEST/HEAL)
- `nudge_director.py` - Behavioral nudges
- `shadow_lab.py` - A/B testing

#### Governance (app/brain/governance/)
**Purpose**: Compliance, verification, strategic planning

**Modules**:
- `strategic_ceo.py` - 2-year planning, chairman approval
- `compliance_engine.py` - Auto-compliance fixes
- `auditor.py` - External verification
- `agent_health_monitor.py` - Agent updates

#### Intelligence (app/brain/intelligence/)
**Purpose**: Analysis, prediction, task management

**Modules**:
- `prescience.py` - Timeline prediction
- `evaluator.py` - Suggestion protocol
- `incubator.py` - CEO task queue

#### Communication (app/brain/communication/)
**Purpose**: Human-like interaction

**Modules**:
- `founder_persona.py` - Conversational AI

#### Auto-Coding (app/brain/)
**Purpose**: Autonomous code writing

**Modules**:
- `auto_coder.py` - Issue detection → Code generation → Deployment

---

### Services Layer (app/services/)
**Purpose**: Core infrastructure services

**Services**:
- `forge.py` - Code deployment engine
- `zero_downtime_deployer.py` - Hot-reload deployment
- `gatekeeper.py` - OTP verification
- `codex.py` - AI code generation
- `log_intelligence.py` - Log analysis

---

### Security Layer (app/security/)
**Purpose**: Security hardening & protection

**Modules**:
- `sanitizer.py` - Data sanitization (prevent AI leaks)
- `intel_guard.py` - Competitive intelligence protection
- `constitutional_guard.py` - Constitutional enforcement
- `redis_manager.py` - Connection pooling
- `anti_fingerprint.py` - Anti-fingerprinting

---

### Core Layer (app/core/)
**Purpose**: Configuration & governance

**Modules**:
- `constitution.yaml` - Immutable governance rules (Bharat.2.0)
- `lawyer.py` - Constitution parser
- `config.py` - Environment configuration
- `succession.py` - Dynasty management (legacy, disabled)

---

## 🔄 Proposed Reorganization (Optional)

Current structure is functional but could be improved:

### Option 1: Keep Current (Simpler)
```
app/brain/
  ├── c_suite/          # All C-suite agents
  ├── [other modules]   # Flat structure
```

### Option 2: Reorganize by Domain (Cleaner)
```
app/brain/
  ├── executives/       # C-suite agents
  ├── protocols/        # Bharat Protocol
  ├── economics/        # Invisible Hand
  ├── governance/       # Compliance & strategy
  ├── intelligence/     # Analysis & prediction
  └── communication/    # Founder Persona
```

**Recommendation**: Keep current structure for now. It's functional and reorganization can introduce bugs.

---

## 🎯 Key Principles

1. **Separation of Concerns**: Each module has single responsibility
2. **Clear Boundaries**: API → Brain → Services → Core
3. **Domain Expertise**: C-suite agents are specialists
4. **Security First**: Security layer protects all operations
5. **Zero Downtime**: Hot-reload for all deployments

---

**Status**: Codebase is well-organized and production-ready. No reorganization needed unless scaling requires it.
