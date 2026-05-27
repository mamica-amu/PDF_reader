# Pamięć projektu

## Decyzje techniczne

- Backend: Python, Flask, PyMuPDF.
- Frontend: statyczny HTML, CSS i JavaScript bez bundlera.
- Wyniki ekstrakcji są zapisywane lokalnie w katalogu `outputs/`.
- Aplikacja działa jako lokalne narzędzie przeglądarkowe, bez zewnętrznej bazy danych.

## Format danych

- `manifest.json` jest głównym plikiem opisującym wynik przetwarzania.
- `text.json` przechowuje tekst z podziałem na strony i bloki.
- `header.txt` przechowuje nagłówek wyeksportowany z pierwszej strony PDF.
- `document.html` przechowuje konwersję PDF do HTML.

## Założenia

- Aplikacja jest uruchamiana lokalnie.
- Użytkownik ma prawo przetwarzać wskazane pliki PDF.
- Prywatne repozytorium GitHub wymaga podania adresu zdalnego lub zalogowanego narzędzia `gh`.
