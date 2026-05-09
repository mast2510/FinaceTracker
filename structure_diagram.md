```mermaid
graph TD
    %% Nodes
    U(("👤 User"))
    TG["📱 Telegram Bot\n(Interface)"]
    API["⚡ FastAPI Application\n(Backend)"]
    SVC_AI["🧩 AI Service\n(layer in FastAPI)"]
    SVC_EXP["📊 Expense Service\n(layer in FastAPI)"]
    Parse["🧠 AI Parser\n(OpenAI GPT)"]
    Cache(("⚡ Cache / Rate limiter"))
    Queue(("📨 Task Queue\n(Optional)"))
    Worker["⚙️ Worker Service\n(Background jobs)"]
    DB(("🗄️ PostgreSQL Database\n(Supabase)"))
    
    %% Edges
    U -- "Sends natural language\nexpense messages" --> TG
    TG -- "Webhook pushes\nmessage data" --> API
    API -- "Routes request\nto services" --> SVC_EXP
    SVC_EXP -- "Calls AI service\nfor extraction" --> SVC_AI
    SVC_AI -- "Checks cache /\nrate limits" --> Cache
    Cache -- "Cache miss" --> Parse
    Parse -- "Returns structured\nJSON data" --> SVC_AI
    SVC_AI -- "Returns parsed\ndata" --> SVC_EXP
    SVC_EXP -- "Uses SQLAlchemy\nto Insert/Query" --> DB
    SVC_EXP -- "Optionally enqueue\nlong-running tasks" --> Queue
    Queue -- "Dispatches jobs" --> Worker
    Worker -- "Async writes /\nre-computations" --> DB
    API -- "Sends confirmation\nHTTP response" --> TG
    TG -- "Delivers status\nto user" --> U
    
    %% Styling
    classDef external fill:#2d3748,stroke:#4a5568,stroke-width:2px,color:#fff
    classDef app fill:#2b6cb0,stroke:#63b3ed,stroke-width:2px,color:#fff
    classDef ai fill:#805ad5,stroke:#b794f4,stroke-width:2px,color:#fff
    classDef infra fill:#718096,stroke:#CBD5E0,stroke-width:2px,color:#fff
    classDef db fill:#2f855a,stroke:#68d391,stroke-width:2px,color:#fff
    
    class U,TG external
    class API,SVC_AI,SVC_EXP,Worker app
    class Parse ai
    class Cache,Queue infra
    class DB db