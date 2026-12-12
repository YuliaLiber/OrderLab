# Запуск OrderLab на Intel macOS

## Призначення

Одна програма C# компілюється окремо під Windows x64 та macOS Intel (`osx-x64`). Наявність Windows-файла `.exe` не означає можливість його запуску на Mac.

## Системні вимоги

Для складання програми потрібен .NET SDK, сумісний з установленою версією macOS і архітектурою Intel x64. Для Native AOT використовуються локальні Xcode Command Line Tools. Актуальну підтримку операційних систем наведено в офіційній документації .NET.

## Порядок перевірки

1. Меню Apple → **About This Mac**: записати версію macOS, переконатися, що процесор Intel.
2. З офіційного сайту .NET отримати **SDK x64 для macOS**, якщо поточна ОС його підтримує. Не вибирати Arm64 (це для Apple Silicon).
3. У Terminal відкрити кореневу папку `OrderLab` та перевірити `dotnet --info`.
4. Якщо SDK працює, перевірити вихідний код:

   ```bash
   dotnet run --project src/OrderLab/OrderLab.csproj -c Release -- selftest
   dotnet run --project src/OrderLab/OrderLab.csproj -c Release -- smoke
   ```

   Контрольні рядки: `selftest=passed`, `ok=true`, `program=OrderLab`.
5. Для Native AOT потрібні локальні інструменти Apple (Xcode Command Line Tools), наприклад `xcode-select --install`. Native AOT для macOS не створюється з Windows.
6. За наявності сумісної системи та SDK запустити:

   ```bash
   python3 scripts/publish_all.py
   python3 scripts/measure_all.py
   python3 scripts/'Аналіз результатів.py' \
     --input artifacts/reports/osx-x64/'Вимірювання.csv' \
     --output artifacts/reports/osx-x64/'Підсумок'
   ```

   Або `python3 scripts/run_all.py` для повної послідовності.
7. Якщо будь-який крок завершиться помилкою, зберегти **реальне повідомлення**; не запускати наступний етап із неповним комплектом.

## Де будуть файли

- `artifacts/publish/osx-x64/` – п'ять локальних публікацій macOS після їх успішного складання.
- `artifacts/reports/osx-x64/` – реальні вимірювання на Mac (якщо проведено).
- Windows-дані з попереднього дослідження зберігаються окремо й не повинні підписуватися як macOS-результати.

Протокол для macOS містить версію системи, дані `dotnet --info` та фактичні результати виконання. У скриншотах не слід відображати локальні імена користувачів та домашні шляхи.

Джерела: <https://github.com/dotnet/core/blob/main/release-notes/10.0/supported-os.md>, <https://learn.microsoft.com/en-us/dotnet/core/deploying/native-aot/cross-compile>.
