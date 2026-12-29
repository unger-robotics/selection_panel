# Baut aus jeder Markdown-Datei in docs/handbuch/ ein PDF daneben (pandoc + XeLaTeX).
#
#   make                    alle Handbücher
#   make anwenderdoku.pdf   nur eines
#   make clean              erzeugte PDFs löschen
#
# Voraussetzungen: pandoc >= 3.10, XeLaTeX mit siunitx und pdflscape, rsvg-convert, python3.
#
# latex/ ist eine unveränderte Teilkopie von
# https://github.com/unger-robotics/schreiben_md_pdf (Stand 46c5580, 2026-12-29).
# Fehlerbilder erklärt dort latex/BUILD-HINWEISE.md.

SRC := $(filter-out README.md CLAUDE.md,$(wildcard *.md))
PDF := $(SRC:.md=.pdf)
SVG := $(wildcard images/*.svg)
SVGPDF := $(SVG:.svg=.pdf)

FILTER := callouts tabellenkopf linkfussnoten codeblock tabellenumbruch \
	mdcode loesungen querformat feinsatz
WERKZEUGE := $(wildcard latex/*.lua latex/*.py latex/*.tex latex/*.theme latex/*.pdf)

TOC := --toc --toc-depth=2
RAND := margin=3cm
PANDOC_OPTS = -f markdown+tex_math_single_backslash \
	--pdf-engine=xelatex $(TOC) \
	-H latex/amr-notes-style.tex \
	$(patsubst %,--lua-filter=latex/%.lua,$(FILTER)) \
	--syntax-highlighting=latex/amr-code.theme \
	-V lang=de-DE -V papersize=a4 -V geometry:$(RAND) \
	-V fontsize=11pt -V colorlinks=true

all: $(PDF)

# Eine DIN-A4-Seite: ohne Inhaltsverzeichnis, oben und unten schmalerer Rand
kurzuebersicht.pdf: TOC :=
kurzuebersicht.pdf: RAND := margin=3cm,top=2.2cm,bottom=1.8cm

# Nur die Schriften aus latex/fonts/ verwenden, unter macOS auch nicht CoreText.
images/%.pdf: images/%.svg latex/fonts.conf
	FONTCONFIG_FILE="$(CURDIR)/latex/fonts.conf" PANGOCAIRO_BACKEND=fc \
	  rsvg-convert -f pdf -o "$@" "$<"

%.pdf: %.md $(WERKZEUGE) $(SVGPDF) $(wildcard images/*.png images/*.jpg)
	feld() { sed -n -E "s/^$$1: *\"?([^\"]*)\"?.*/\1/p" "$<" | head -1; }; \
	python3 latex/prewiki.py < "$<" | pandoc - -o "$@" --resource-path=. $(PANDOC_OPTS) \
	  -M title="$$(feld titel)" \
	  -M subtitle="$$(feld untertitel)" \
	  -V header-includes="\def\AmrTitleImage{}" \
	  -V header-includes="\def\AmrTags{$$(python3 latex/tags.py < "$<")}"

clean:
	rm -f $(PDF) $(SVGPDF)

.PHONY: all clean
# Grafik-PDFs behalten, sonst löscht make sie nach jedem Lauf
.SECONDARY: $(SVGPDF)
