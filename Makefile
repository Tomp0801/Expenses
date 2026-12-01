all: ui build

ui: ui_overview.py

build: dist/Expenses

ui_overview.py:
	uv run pyuic6 ui/Overview.ui -o ui_overview.py
dist/Expenses: ui_overview.py
	uv run pyinstaller --onefile --name Expenses --log-level INFO app.py

clean:
	rm ui_overview.py
	rm -rf dist/*
	rm -rf build/*