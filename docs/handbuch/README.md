# Handbücher

| Datei | Für wen |
|-------|---------|
| [anwenderdoku.md](anwenderdoku.md) | Panel anschließen, bedienen, Bilder und Töne austauschen, Störungen beheben |
| [entwicklerdoku.md](entwicklerdoku.md) | Firmware, Protokoll, Server und Dashboard ändern, testen und ausliefern |

## PDFs bauen

```bash
cd docs/handbuch
make            # anwenderdoku.pdf und entwicklerdoku.pdf
make clean      # erzeugte PDFs löschen
```

Voraussetzungen: pandoc ab 3.10, XeLaTeX mit `siunitx` und `pdflscape`, `rsvg-convert` (macOS: `brew install pandoc librsvg`), Python 3. Die PDFs stehen in `.gitignore`.

Angaben wie `\qty{5}{\second}` sind LaTeX (siunitx) und erscheinen im PDF als „5 s“.

## Herkunft und Lizenz

`latex/` ist eine unveränderte Teilkopie von [schreiben_md_pdf](https://github.com/unger-robotics/schreiben_md_pdf) (Stand `46c5580`). Änderungen am Layout gehören dorthin und werden von dort übernommen. Die Lizenzen stehen in [latex/LICENSE](latex/LICENSE): Code MIT, Logo und QR-Code ausgenommen, Schriften mit eigenem Lizenztext in `latex/fonts/`.
