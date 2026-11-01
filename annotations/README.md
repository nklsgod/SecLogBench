# annotations/

Soll-Zustand je Anwendung: an welchen Stellen im unveränderten Quellcode ein
Ereignis aus dem Katalog (`catalog/events.yaml`) protokolliert werden muss.
Eine Datei je Anwendung (`teedy.yaml`, `roller.yaml`). Der Katalog selbst ist
anwendungsunabhängig; Codeanker stehen ausschließlich hier.

Format: siehe `schema.md`. Prüfung: `python annotations/annotation_tool.py --check`.
