# README

>> Package to pull my transactions from online transaction alerts and display it in a (dashboard?)

## Architecture
```
┌─────────────┐      ┌─────────────┐      ┌─────────────┐
│ email-puller│ -->  │ ml-processor│ -->  │ visualizer  │
│  (service)  │      │  (service)  │      │  (service)  │
└─────────────┘      └─────────────┘      └─────────────┘
       │                     │                     │
       └─────────────────────┴─────────────────────┘
                             │
                      ┌──────▼──────┐
                      │  PostgreSQL │
                      │  (storage)  │
                      └─────────────┘
```