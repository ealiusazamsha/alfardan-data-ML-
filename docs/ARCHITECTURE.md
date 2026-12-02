# Data lifecycle

```mermaid
flowchart TD
 A[Mock CSV or authorized ERP CRM PMS connectors] --> B[Bronze raw objects and manifests]
 B --> C[Profiling and validation]
 C -->|Reject| Q[Quarantine]
 C -->|Accept| D[Silver canonical records]
 D --> E[Gold facts and KPIs]
 D --> F[Labels if needed and features]
 F --> G[Train evaluate register deploy]
 E --> H[FastAPI authorized queries]
 G --> H
 H --> I[React dashboards and AI assistant]
 I --> J[Monitoring and feedback]
 J -.-> C
 J -.-> F
```

Governance, security, audit, lineage and reconciliation span all layers. LLMs explain validated metrics rather than inventing or calculating authoritative financial totals. 
