# DayGoof architecture

- **The slides:** https://claude.ai/artifact/FyaEFEiDGT3XJu2rwMRS2n (private to the owner)
- **The short written version:** [ARCHITECTURE.md](ARCHITECTURE.md)

## The drawings

| Drawing | Edit | View |
|---|---|---|
| System overview | [excalidraw](system-overview.excalidraw) | [png](system-overview.png) |
| Inside the server | [excalidraw](mcp-server.excalidraw) | [png](mcp-server.png) |
| Inside the app | [excalidraw](phone-app.excalidraw) | [png](phone-app.png) |
| Synchronous and asynchronous JavaScript | [excalidraw](async-js.excalidraw) | [png](async-js.png) |
| Ringing on time | [excalidraw](alarm-on-time.excalidraw) | [png](alarm-on-time.png) |
| The ring on Android | [excalidraw](alarm-android.excalidraw) | [png](alarm-android.png) |
| The ring on iPhone | [excalidraw](alarm-iphone.excalidraw) | [png](alarm-iphone.png) |
| The assistant | [excalidraw](assistant.excalidraw) | [png](assistant.png) |
| The secretary: what happens after Skip | [excalidraw](secretary.excalidraw) | [png](secretary.png) |
| Step by step: I ask the assistant | [excalidraw](sequence-chat.excalidraw) | [png](sequence-chat.png) |
| Asking and showing before doing | [excalidraw](cards.excalidraw) | [png](cards.png) |
| A conversation, and who does what | [excalidraw](voice-talk.excalidraw) | [png](voice-talk.png) |
| The memory | [excalidraw](memory.excalidraw) | [png](memory.png) |
| “Okay DayGoof” | [excalidraw](okay-daygoof.excalidraw) | [png](okay-daygoof.png) |
| The timer and the alarm | [excalidraw](timer.excalidraw) | [png](timer.png) |
| The glass | [excalidraw](glass.excalidraw) | [png](glass.png) |
| Step by step: I change my plan | [excalidraw](sequence-plan-update.excalidraw) | [png](sequence-plan-update.png) |
| Step by step: the alarm rings | [excalidraw](sequence-alarm-fires.excalidraw) | [png](sequence-alarm-fires.png) |
| Hosting on Oracle | [excalidraw](hosting.excalidraw) | [png](hosting.png) |
| Three places for the server | [excalidraw](hosting-ways.excalidraw) | [png](hosting-ways.png) |
| Connecting the phone | [excalidraw](connect-phone.excalidraw) | [png](connect-phone.png) |
| Many customers | [excalidraw](customers.excalidraw) | [png](customers.png) |
| Step by step: signing in | [excalidraw](sequence-sign-in.excalidraw) | [png](sequence-sign-in.png) |
| The limits that protect my money | [excalidraw](cost-guard.excalidraw) | [png](cost-guard.png) |
| Data model: the plan | [excalidraw](data-model.excalidraw) | [png](data-model.png) |
| Data model: memory and chat | [excalidraw](data-model-memory.excalidraw) | [png](data-model-memory.png) |
| Data model: customers | [excalidraw](data-model-customers.excalidraw) | [png](data-model-customers.png) |
| Why these columns | [excalidraw](data-model-why.excalidraw) | [png](data-model-why.png) |

Open a drawing with the VS Code extension "Excalidraw" (pomdtr.excalidraw-editor), or drag it onto excalidraw.com.

**Colours:** blue = phone, cyan = server, yellow = Claude, orange = stored data, red = alarm and security, green = rules and sync, pink = things I tap, gray = everything else.

## Changing something

The drawings come from [diagrams.py](diagrams.py). Shapes you add by hand are kept when it runs again. The slides come from [tools/deck](tools/deck): the chapters are in `ch1_start.py` to `ch9_build.py`. The code on the slides is copied from the real files in `server/` and `app/`, so run this again after changing code.

    python docs/architecture/diagrams.py
    python docs/architecture/tools/render.py
    cd docs/architecture/tools/deck
    python make.py <output folder>
    python check.py <output folder>

`check.py` measures the text, so install the font IBM Plex Sans first. `tools/build_deck.js` is the old PowerPoint builder and isn't used any more.
