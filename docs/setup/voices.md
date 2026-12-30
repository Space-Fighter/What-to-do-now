# The models behind the voice

They run on the phone through [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx) (Apache 2.0). The app loads the two large ones from the release pages of sherpa-onnx, after asking.

| Model | What it does | Licence |
|---|---|---|
| Silero VAD | Notices when somebody speaks | MIT |
| Parakeet TDT 0.6B v2, by NVIDIA | Turns sound into text, on phones with 6 GB of memory or more | CC BY 4.0: DayGoof must name NVIDIA |
| Moonshine base, English | The same, on smaller phones | MIT |
| Supertonic 3 | Turns text into a voice | OpenRAIL-M for the model |

## What OpenRAIL-M means for DayGoof

- An app that costs money may use it.
- Its list of forbidden uses also counts for the customers of DayGoof, so it belongs into the terms of use before the app goes into a store. The most important ones: don't pretend that the voice is a real person, don't deceive anybody with it, and don't break the law.
- DayGoof says in Settings that the voice is made by an AI.

This is a summary, not legal advice. Read the licence itself before the app goes into a store.
