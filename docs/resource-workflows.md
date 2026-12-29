# Arbeitsabläufe für Codex und Antigravity

Die Rolle **Workflow- und Ressourcenverantwortung** pflegt die [Anweisungen in Miro](https://miro.com/app/board/uXjVE_W1lTU=/?moveToWidget=3458764694483766534&cot=14). Die Rolle **Repository-Pflege** hält diese Anleitung auf GitHub aktuell.

## Codex Desktop · Lizenz 1

Lizenz 1 ist das Hauptkonto. Prüfe im Profil das aktive Konto, den Workspace und den Pro-Tarif. Öffne Party People Life und gleiche den lokalen Worktree und den Branch mit dem Auftrag ab.

1. Bei einem Nutzungslimit halte Auftrag, Issue, Worktree, Git-Stand, offene Änderungen und nächsten Schritt in einer Übergabenotiz fest.
2. Wechsle zu Lizenz 2. Prüfe bei der Rückkehr zu Lizenz 1 den aktuellen Git-Stand und die Projektverbindungen, bevor du den nächsten Schritt ausführst.

## Codex Desktop · Lizenz 2

Lizenz 2 dient als Reserve bei einem Nutzungslimit.

1. Melde das aktive Konto im Profil der Desktop-App ab.
2. Wähle **Sign in with ChatGPT** und melde dich im Browser mit dem zweiten Konto an.
3. Prüfe in der Desktop-App Konto, Workspace und Pro-Tarif. Kontrolliere, ob das Projekt und die bisherigen Chats sichtbar sind.
4. Öffne denselben lokalen Worktree. Vergleiche `git status -sb` mit der Übergabenotiz und prüfe die benötigten Projektverbindungen.
5. Starte einen neuen Task mit der Übergabenotiz. Prüfe den Wiedereinstieg mit einer kurzen Aufgabe im selben Worktree.

**Beobachtung des Projektinhabers.** Beim Wechsel von Lizenz 1 zu Lizenz 2 waren das Projekt und seine bisherigen Chats in der Desktop-App weiterhin sichtbar. Der Projektinhaber begann anschließend einen neuen Task.

**Rückkehr zu Lizenz 1.** Aktualisiere die Übergabenotiz, melde dich in der App ab und im Browser mit dem Hauptkonto an. Wiederhole die Prüfungen aus Schritt 3 und 4.

## Antigravity · Google AI Pro Trial

Antigravity übernimmt ausschließlich auf ausdrücklichen Auftrag des Projektinhabers.

1. **Übergabe.** Codex erstellt einen Checkpoint mit Issue, Worktree, Branch, Commit, offenen Änderungen, Prüfergebnissen und nächstem Schritt.
2. **Einrichtung.** Melde dich mit dem Google-Konto des Trials an. Prüfe Tarif und Modelle. Öffne denselben Worktree und prüfe unter **Customizations → Rules** die `AGENTS.md`.
3. **Freigaben.** Wähle für das Terminal **Request Review** oder **Require Review** und für **Plan Review** die Option **Always Ask**, sofern verfügbar. Die Bezeichnungen hängen von der Version ab.
4. **Übernahme.** Vergleiche Checkpoint und Git-Status. Bestätige die Übernahme nach dem Abgleich und prüfe den Einstieg mit einer kurzen Aufgabe im selben Worktree.
5. **Rückgabe.** Antigravity dokumentiert Änderungen, Prüfergebnisse und nächste Schritte. Codex prüft den zurückgegebenen Stand und übernimmt wieder.

[Codex-Anmeldung](https://learn.chatgpt.com/docs/auth) · [Antigravity-Freigaben](https://antigravity.google/docs/permissions/) · [Antigravity-Regeln](https://antigravity.google/docs/rules/?tab=ide)
