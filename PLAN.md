# Plan projektu

## Cel

Przygotować aplikację przeglądarkową, która dla pliku PDF rozdziela treść na kontenery danych: tekst, obrazy, HTML oraz pliki pomocnicze do przeglądania i dalszego przetwarzania.

## Zakres

1. Interfejs jednookienkowy do przesłania pliku PDF albo pobrania go z URL.
2. Backend do analizy PDF i zapisu wyników lokalnie.
3. Ekstrakcja warstwy tekstowej z podziałem na strony i bloki.
4. Ekstrakcja obrazów osadzonych w dokumencie.
5. Konwersja stron PDF do HTML.
6. Render stron do PNG jako warstwa podglądu.
7. Eksport nagłówka z pierwszej strony do `header.txt`.
8. Opcje usuwania kontenerów PDF: tekst, obrazy, tekst i obrazy.
9. Dokumentacja lokalna oraz repozytorium Git.

## Ryzyka

- PDF-y skanowane bez OCR mogą nie zawierać warstwy tekstowej.
- Część obrazów może być współdzielona między stronami przez ten sam obiekt PDF.
- Konwersja HTML zależy od jakości struktury źródłowego PDF.
- Usuwanie tekstu działa przez redakcję bloków tekstowych i może nie odtworzyć idealnie tła dokumentu.

## Następne kroki

- Dodać OCR dla skanów bez tekstu.
- Dodać kolejkę zadań dla dużych PDF.
- Dodać testy regresyjne na zestawie przykładowych dokumentów.
- Dodać publikację do prywatnego repozytorium GitHub po wskazaniu zdalnego adresu.
