---
name: project-deep-dive
description: Makes or updates the slides and Excalidraw diagrams that teach a project completely, as a Claude deck. Use when asked for project slides, a "PPT", a "Claude deck", a project tutorial, or Excalidraw diagrams of a project.
---

# Project deep dive

Every rule here comes from the owner. Don't change the format, and don't add rules or sections of your own.

## The goal

"Make the slides as if you are giving me a full length tutorial on how to build the project from system design, AI system design perspective and stuff. Explain each and every thing in a simple, short but completely clear manner."

"Me being able to understand the project is very important."

## The deck

- Make a **Claude deck**. "PPT" means this too. It never means a Microsoft PowerPoint file or a JavaScript file.
- Keep updating the deck while working, so the owner can read along.
- Follow a clear logical order. The owner reads the slides while chatting about the code.
- Use the same font as the AutopilotFocus slides: IBM Plex Sans.
- Say which languages and libraries are used, and what for, before using them.

## How to write

- Write complete sentences that say exactly what a thing represents. A short label such as "kind" isn't an explanation.
- Simple and short, but completely clear.

## Concept first, then code

Explain the concept before the slide of the file that uses it, "with full on diagrams". Example from the owner: `pipeline.py` implements an agent loop, so explain agent loops before the `pipeline.py` slide. The concept must relate to the crucial library functions in the code.

Do this for every key concept in the project. The owner named: agent loops, embeddings with some math, FAISS and its dimension parameter, the database engine, synchronous and asynchronous code, and how an alarm rings at the right time.

## Each database table

- What the table is for.
- What each column represents, in a complete sentence.
- How it is linked to other tables.

## Each file

- What it is for.
- Which tables it uses.
- What it connects to.
- Whether it is an API.
- Each function in the file, explained.
- The crucial code, explained.

## Each API

Each endpoint is clearly mentioned and explained.

## Each crucial library function

Each parameter is explained in plain words.

## Excalidraw diagrams

- Put the diagrams inside the slides, completely readable there. The owner will not switch between the slides and Excalidraw.
- Add the concepts to the Excalidraw diagrams too, not only to the slides.
