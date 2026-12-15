# Diagrams (actual implemented system)

All diagrams use Mermaid and describe the code in this repository. They render
in GitHub, VS Code and most Markdown viewers.

## 1. System architecture

```mermaid
flowchart TB
    subgraph Client["Browser (React 18 + Vite)"]
        UI["Pages: Landing, Auth, Chat, History, Profile,<br/>Dashboard, Evaluation, Privacy, About"]
        APIJS["api.js fetch wrapper"]
        UI --> APIJS
    end

    subgraph Server["FastAPI service (backend/)"]
        Main["main.py<br/>CORS, security headers, Origin check,<br/>rate limit, static frontend"]
        Auth["routers/auth + consent"]
        ChatR["routers/chat"]
        Conv["routers/conversations"]
        Ins["routers/insights"]
        EvalR["routers/evaluation"]
        Services["services.py<br/>consent, safety, profile, reply, save"]
        Main --> Auth
        Main --> ChatR
        Main --> Conv
        Main --> Ins
        Main --> EvalR
        ChatR --> Services
    end

    subgraph Engine["AI engine (ai_engine/)"]
        Safety["safety_rules.py<br/>deterministic, fixed messages"]
        Signals["nlp/signals.py<br/>7 signal families"]
        Profiler["trust_profiling/profiler.py<br/>scores, confidence, trajectory"]
        ML["trust_profiling/ml_model.py<br/>TF-IDF + logistic regression"]
        Response["response_engine/<br/>safety -> facts -> style"]
        LLM["llm_client.py<br/>optional, guarded"]
        EvalScripts["evaluation/*.py<br/>reports on synthetic data"]
    end

    subgraph Storage["Storage"]
        DB[("SQLite (default) or PostgreSQL<br/>users, consents, conversations,<br/>messages, profile_snapshots, safety_events")]
        Files[("data/evaluation/*.json")]
    end

    APIJS -->|"HTTP /api, HttpOnly cookie"| Main
    Services --> Profiler
    Services --> ML
    Services --> Response
    Profiler --> Signals
    Response --> Safety
    Response -.->|"only style paragraph"| LLM
    Auth --> DB
    Conv --> DB
    Ins --> DB
    Services --> DB
    EvalR --> Files
    EvalScripts --> Files
    EvalScripts --> Safety
    EvalScripts --> Profiler
    EvalScripts --> Response
```

## 2. Use-case diagram

```mermaid
flowchart LR
    User(("User"))
    Admin(("Persistent storage"))

    subgraph TrustCheck["TrustCheck system"]
        UC1["Register / sign in / sign out"]
        UC2["Accept safety notice and choose consent"]
        UC3["Describe a symptom in chat"]
        UC4["Receive safety alert + general information"]
        UC5["View tentative interaction profile and signals"]
        UC6["Open or delete conversation history"]
        UC7["View trust profile dashboard"]
        UC8["View evaluation dashboard"]
        UC9["Change consent / delete all data / delete account"]
    end

    User --> UC1
    User --> UC2
    User --> UC3
    UC3 --> UC4
    UC3 --> UC5
    User --> UC6
    User --> UC7
    User --> UC8
    User --> UC9
    UC1 --> Admin
    UC6 --> Admin
    UC9 --> Admin

    UC4 -.->|"always runs, cannot be disabled"| SafetyNote["Safety engine"]
    UC5 -.->|"only with consent"| ProfileNote["Rule profiler + model comparison"]
```

## 3. Data-flow diagram (one chat message)

```mermaid
flowchart LR
    U["User message + optional numbers"]
    C["Consent check<br/>accept_terms required"]
    S["Safety check<br/>check_symptoms()"]
    P["Trust profiler<br/>if allow_profile_analysis"]
    M["ML model comparison<br/>if allow_profile_analysis"]
    R["Response builder<br/>fixed safety first"]
    L["Optional LLM<br/>style paragraph only, filtered"]
    D[("Database<br/>if allow_history")]

    U --> C
    C -->|"403 if not accepted"| Stop["Request rejected"]
    C --> S
    C --> P
    C --> M
    S --> R
    P --> R
    M --> R
    R -.->|"safe text only"| L
    L -.-> R
    R --> Resp["JSON reply:<br/>reply, safety, profile, ml,<br/>style_name, sections, flags"]
    C --> D
    R --> D
```

## 4. Entity-relationship diagram

```mermaid
erDiagram
    USER ||--o| CONSENT : has
    USER ||--o{ CONVERSATION : owns
    CONVERSATION ||--o{ MESSAGE : contains
    CONVERSATION ||--o{ PROFILE_SNAPSHOT : records
    CONVERSATION ||--o{ SAFETY_EVENT : records

    USER {
        int id PK
        string email UK
        string display_name
        string password_hash
        datetime created_at
    }
    CONSENT {
        int id PK
        int user_id FK
        bool accept_terms
        bool allow_history
        bool allow_profile_analysis
        bool allow_research_use
        datetime updated_at
    }
    CONVERSATION {
        int id PK
        int user_id FK
        string title
        datetime created_at
        datetime updated_at
    }
    MESSAGE {
        int id PK
        int conversation_id FK
        string role
        text content
        datetime created_at
        string safety_severity
        string profile
        string style_name
        bool is_safety_override
        text signals_json
    }
    PROFILE_SNAPSHOT {
        int id PK
        int conversation_id FK
        string profile
        string evidence
        float over_score
        float under_score
        datetime created_at
    }
    SAFETY_EVENT {
        int id PK
        int conversation_id FK
        string severity
        text matched_json
        datetime created_at
    }
```

Indexes: `users.email` unique, `conversations(user_id, updated_at)`,
`messages(conversation_id, id)`, `profile_snapshots(conversation_id, created_at)`,
`safety_events(conversation_id, created_at)`. Foreign keys cascade on delete and
SQLite runs with `PRAGMA foreign_keys=ON`.

## 5. Sequence diagram: chat request

```mermaid
sequenceDiagram
    actor User
    participant UI as React Chat page
    participant API as FastAPI /api/chat
    participant Svc as services.handle_message
    participant DB as Database
    participant Prof as Profiler
    participant ML as ML model
    participant Resp as Response engine
    participant Safe as Safety rules

    User->>UI: Type symptom and press Send
    UI->>API: POST /api/chat {message, conversation_id?, numbers?}
    API->>Svc: handle_message(...)
    Svc->>DB: Read consent
    alt terms not accepted
        Svc-->>UI: 403 error
    else accepted
        Svc->>DB: Save user message (if history on)
        Svc->>Prof: analyse_conversation(texts, numbers)
        Prof-->>Svc: profile, scores, confidence, signals, reasons
        Svc->>ML: predict(texts)
        ML-->>Svc: model comparison (optional)
        Svc->>Resp: generate_reply(texts, numbers, profile)
        Resp->>Safe: check_symptoms(joined text)
        Safe-->>Resp: severity + fixed message
        Resp-->>Svc: reply sections, style_name, flags
        Svc->>DB: Save assistant message, snapshot, safety event (if history on)
        Svc-->>API: response payload
        API-->>UI: JSON reply
        UI->>User: Render safety banner, reply, profile panel
    end
```

## 6. Safety decision state diagram

```mermaid
stateDiagram-v2
    [*] --> Normalise
    Normalise --> MatchConcepts
    MatchConcepts --> CheckClause
    CheckClause --> LiveUrgent: urgent sign not denied
    CheckClause --> Structural: chest sensation not denied
    CheckClause --> Companion: chest + sweating/nausea/arm/jaw
    CheckClause --> DangerPair: fever+stiff neck or chest+breathing
    CheckClause --> DeniedUrgent: urgent sign denied
    CheckClause --> Soon: doctor-soon sign
    CheckClause --> Ambiguous: vague body words
    CheckClause --> Routine: nothing found
    LiveUrgent --> Urgent
    Structural --> Urgent
    Companion --> Urgent
    DangerPair --> Urgent
    DeniedUrgent --> SeeDoctorSoon: + clarification note
    Soon --> SeeDoctorSoon
    Ambiguous --> SeeDoctorSoon: + clarification note
    Urgent: URGENT fixed message, style paused
    SeeDoctorSoon: SEE_DOCTOR_SOON fixed message
    Routine: ROUTINE fixed message
```

## 7. Class diagram: backend models

```mermaid
classDiagram
    class User {
+int id
+str email
+str display_name
+str password_hash
+datetime created_at
    }
    class Consent {
+int id
+int user_id
+bool accept_terms
+bool allow_history
+bool allow_profile_analysis
+bool allow_research_use
+datetime updated_at
    }
    class Conversation {
+int id
+int user_id
+str title
+datetime created_at
+datetime updated_at
    }
    class Message {
+int id
+int conversation_id
+str role
+str content
+datetime created_at
+str safety_severity
+str profile
+str style_name
+bool is_safety_override
+str signals_json
    }
    class ProfileSnapshot {
+int id
+int conversation_id
+str profile
+str evidence
+float over_score
+float under_score
+datetime created_at
    }
    class SafetyEvent {
+int id
+int conversation_id
+str severity
+str matched_json
+datetime created_at
    }
    User "1" --> "0..1" Consent
    User "1" --> "0..*" Conversation
    Conversation "1" --> "0..*" Message
    Conversation "1" --> "0..*" ProfileSnapshot
    Conversation "1" --> "0..*" SafetyEvent
```
