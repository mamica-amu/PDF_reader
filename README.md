# Czytanie PDF

Jednookienkowa aplikacja przeglądarkowa do pobierania plików PDF, ekstrakcji kontenerów danych i przeglądania warstw dokumentu.

## Funkcje

- wczytanie PDF z dysku lub pobranie PDF z adresu URL,
- przeciąganie plików PDF do okna aplikacji,
- lokalny podgląd PDF przed przetwarzaniem,
- ekstrakcja warstwy tekstowej do JSON oraz widoku w aplikacji,
- ekstrakcja obrazów osadzonych w PDF,
- konwersja stron PDF do HTML,
- render podglądu stron do PNG,
- podgląd metadanych i diagnostyki przetwarzania,
- eksport nagłówka rozpoznanego z pierwszej strony PDF do dokumentacji wyniku,
- generowanie wariantów PDF z usuniętą warstwą tekstową, obrazkową albo obiema.

## Uruchomienie

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

Aplikacja będzie dostępna pod adresem `http://127.0.0.1:5000`.

## Struktura wyników

Każde przetworzenie tworzy katalog `outputs/<id_wyniku>/` z plikami:

- `original.pdf`
- `text.json`
- `document.html`
- `header.txt`
- `manifest.json`
- `images/`
- `pages/`
- `variants/`
