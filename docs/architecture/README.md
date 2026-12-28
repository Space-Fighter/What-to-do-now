# Architecture

Start with the [Claude deck](https://claude.ai/artifact/FyaEFEiDGT3XJu2rwMRS2n) for the slow, visual version, or [ARCHITECTURE.md](ARCHITECTURE.md) for the full detail.

| Diagram | Edit | View |
|---|---|---|
| System overview | [excalidraw](system-overview.excalidraw) | [png](system-overview.png) |
| MCP server | [excalidraw](mcp-server.excalidraw) | [png](mcp-server.png) |
| Android app | [excalidraw](android-app.excalidraw) | [png](android-app.png) |
| Sequence: I change my plan | [excalidraw](sequence-plan-update.excalidraw) | [png](sequence-plan-update.png) |
| Sequence: an alarm fires | [excalidraw](sequence-alarm-fires.excalidraw) | [png](sequence-alarm-fires.png) |
| Data model | [excalidraw](data-model.excalidraw) | [png](data-model.png) |

Open a board with the VS Code "Excalidraw" extension (pomdtr.excalidraw-editor), or drag it onto excalidraw.com.

**Colours:** blue = phone app, cyan = server, yellow = Claude and notes, orange = stored data, red = alarm and security,
green = rules and sync, pink = things I tap, gray = everything else.

## Changing something

The boards are generated from [diagrams.py](diagrams.py), and the deck's slides from the chapter files in [tools/deck](tools/deck).
Shapes you draw by hand on a board are kept when it is regenerated.

```powershell
python docs/architecture/diagrams.py
python docs/architecture/tools/render.py
python docs/architecture/tools/deck/make.py .deck/out
```
