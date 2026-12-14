# OrderLab — дослідження продуктивності .NET залежно від способу публікації

**OrderLab** — консольний застосунок мовою C# на платформі .NET 10, призначений для моделювання замовлень інтернет-магазину та порівняння продуктивності п’яти конфігурацій публікації: **Framework-dependent, Self-contained, Single-file, ReadyToRun, Native AOT**.

## Автор і курсова робота

- **Автор:** Лібер Юлія Романівна.
- **Група:** ФЕІ-36.
- **Спеціальність:** 122 «Комп’ютерні науки».
- **Навчальний заклад:** Львівський національний університет імені Івана Франка, факультет електроніки та комп’ютерних технологій.
- **Керівник:** асистент Галяткін О. О.
- **Рік виконання:** 2026.
- **Тема:** «Дослідження залежності продуктивності крос-платформених програм від способу їх публікації».
- **GitHub:** https://github.com/YuliaLiber/OrderLab

## Загальна інформація

| Характеристика | Значення |
|---|---|
| Тип проєкту | Консольний застосунок та експериментальні сценарії |
| Мова програмування | C# |
| Платформа | .NET 10 (`net10.0`) |
| Додаткові інструменти | PowerShell, Python 3, .NET CLI |
| Основне середовище експерименту | Windows x64, .NET SDK 10.0.402 |
| Додаткова перевірка | macOS ARM64, .NET 10 SDK |
| Профілі публікації | Framework-dependent, Self-contained, Single-file, ReadyToRun, Native AOT |

Застосунок не використовує базу даних, вебсервер або сторонні бібліотеки для реалізації бізнес-логіки. Для Native AOT потрібні інструменти нативної компіляції; .NET під час публікації може завантажувати необхідні пакети.

**Важливо:** результати Windows x64 і macOS ARM64 отримані в різних середовищах, тому їх не змішують в одну статистичну вибірку. Основні результати курсової роботи — **Windows x64**. Перевірка **macOS ARM64** є додатковим кросплатформним експериментом.

## Функціональні можливості

- Генерація синтетичних замовлень із фіксованим `seed` для відтворюваності.
- Сортування за загальною сумою та датою замовлення.
- Пошук замовлень за ідентифікатором через `Dictionary<int, Order>`.
- Фільтрація за статусом і обчислення статистики (кількість, виручка, середній чек, статуси).
- Експорт замовлень у CSV.
- Вимірювання тривалості операцій через `Stopwatch`.
- Формування контрольної суми `checksum` для перевірки однакових результатів п'яти збірок.

**Режими командного рядка:** `selftest` — самоперевірка; `smoke` — короткий запуск для вимірювання часу старту; `benchmark` — основне навантаження та показники продуктивності.

## Структура проєкту та призначення файлів

```text
OrderLab/
├── README.md
├── .gitignore
├── src/OrderLab/
│   ├── Program.cs
│   ├── Order.cs
│   ├── OrderGenerator.cs
│   ├── OrderOperations.cs
│   ├── Fingerprint.cs
│   └── OrderLab.csproj
├── scripts/
│   ├── Публікація 5 способами.ps1
│   ├── Вимірювання продуктивності.ps1
│   ├── Запустити дослідження.ps1
│   ├── publish_all.py
│   ├── measure_all.py
│   ├── run_all.py
│   ├── publish_arm64.py
│   ├── measure_arm64.py
│   └── Аналіз результатів.py
└── docs/
    ├── Протокол експерименту.md
    └── Запуск на Intel macOS.md
```

| Файл | Призначення |
|---|---|
| `Order.cs` | Модель замовлення та статуси |
| `OrderGenerator.cs` | Детермінована генерація тестових замовлень |
| `OrderOperations.cs` | Сортування, пошук, фільтрація, статистика, CSV-експорт |
| `Fingerprint.cs` | Формування контрольної суми |
| `Program.cs` | Команди `selftest`, `smoke`, `benchmark` і виведення метрик |
| `OrderLab.csproj` | Параметри .NET-проєкту |
| `scripts/*.ps1` | Публікація та експериментальні вимірювання на Windows |
| `scripts/publish_all.py`, `scripts/measure_all.py`, `scripts/run_all.py` | Автоматизована робота на підтримуваних x64-системах |
| `scripts/publish_arm64.py`, `scripts/measure_arm64.py` | Окремі сценарії публікації та вимірювань на Mac ARM64 |
| `scripts/Аналіз результатів.py` | Аналіз CSV, зведені показники та SVG-графіки |
| `docs/` | Протокол експерименту й інструкція для Intel Mac |

**Експериментальні дані:** у вихідному архіві курсової папка `Результати Windows/` розташована поруч із `OrderLab/`, а не всередині неї. У навчальному ZIP для Moodle ця папка має входити до архіву. Файли вимірювань macOS ARM64 створюються локально в `artifacts/reports/osx-arm64/`. Папка `artifacts/` не зберігається у GitHub через `.gitignore`; її відсутність у репозиторії не означає, що вимірювань не було.

## ▶ Запуск проєкту з нуля

### 1. Встановити інструменти

- [.NET 10 SDK](https://dotnet.microsoft.com/download/dotnet/10.0) потрібної архітектури.
- **Python 3.10+** — для автоматизованих сценаріїв і аналізу; для звичайного запуску C# не потрібен.
- **Windows:** PowerShell 5.1+; для Native AOT — Visual Studio Build Tools із компонентом Desktop development with C++ та Windows SDK.
- **macOS:** Xcode Command Line Tools для Native AOT; на ARM64 використовувати ARM64 SDK.

### 2. Отримати вихідний код

```bash
git clone https://github.com/YuliaLiber/OrderLab.git
cd OrderLab
```

Альтернатива — розпакувати ZIP із кодом та відкрити папку `OrderLab` у Visual Studio Code або Terminal.

### 3. Перевірити .NET і запустити програму

**macOS (Terminal):**

```bash
dotnet --info
dotnet run --project src/OrderLab/OrderLab.csproj -c Release -- selftest
dotnet run --project src/OrderLab/OrderLab.csproj -c Release -- smoke
```

**Windows (PowerShell):**

```powershell
dotnet --info
dotnet run --project '.\src\OrderLab\OrderLab.csproj' -c Release -- selftest
dotnet run --project '.\src\OrderLab\OrderLab.csproj' -c Release -- smoke
```

Успішна перевірка повертає `selftest=passed`, а короткий запуск — `ok=true` і `program=OrderLab`.

### 4. Запустити основне навантаження

**macOS (Terminal):**

```bash
dotnet run --project src/OrderLab/OrderLab.csproj -c Release -- benchmark --count 100000 --queries 50000 --export-count 10000 --seed 2026 --output output.csv
```

**Windows (PowerShell):**

```powershell
dotnet run --project '.\src\OrderLab\OrderLab.csproj' -c Release -- benchmark --count 100000 --queries 50000 --export-count 10000 --seed 2026 --output output.csv
```

Параметри задають кількість замовлень, пошукових запитів, записів експорту, `seed` і шлях до CSV. Результати виводяться у форматі `key=value`.

## Публікація п'ятьма способами

| Профіль | Особливість |
|---|---|
| Framework-dependent | Використовує встановлений на комп'ютері .NET Runtime |
| Self-contained | Включає необхідні компоненти .NET Runtime |
| Single-file | Пакує основні компоненти в один виконуваний файл |
| ReadyToRun | Містить попередньо скомпільовані компоненти |
| Native AOT | Створює нативний виконуваний файл до запуску |

Це **п'ять визначених конфігурацій**, а не п'ять взаємовиключних технологій.

**Windows x64 (PowerShell):**

```powershell
& '.\scripts\Публікація 5 способами.ps1' -Rid win-x64
```

**macOS Intel x64:**

```bash
python3 scripts/publish_all.py
```

**macOS ARM64 (Apple Silicon):**

```bash
python3 scripts/publish_arm64.py
```

На macOS ARM64 після публікації скрипт автоматично запускає `selftest` для кожного профілю. Успішний результат — п'ять повідомлень `selftest=passed`.

**Примітка:** `publish_all.py`, `measure_all.py` і `run_all.py` призначені для підтримуваних x64-систем. На Mac ARM64 використовуються окремі файли `publish_arm64.py` і `measure_arm64.py`.

## Вимірювання продуктивності та аналіз

**Windows x64 (PowerShell):**

```powershell
& '.\scripts\Вимірювання продуктивності.ps1' -Repetitions 10 -Warmups 2 -Count 100000 -Queries 50000 -ExportCount 10000 -Seed 2026
python '.\scripts\Аналіз результатів.py' --input '.\artifacts\reports\Вимірювання.csv' --output '.\artifacts\reports\Підсумок'
```

Для запуску всієї Windows-процедури:

```powershell
& '.\scripts\Запустити дослідження.ps1'
```

**macOS ARM64 (Terminal):**

```bash
python3 scripts/measure_arm64.py --repetitions 10 --warmups 2 --count 100000 --queries 50000 --export-count 10000 --seed 2026
python3 'scripts/Аналіз результатів.py' --input 'artifacts/reports/osx-arm64/Вимірювання.csv' --output 'artifacts/reports/osx-arm64/Підсумок'
```

Для кожної ОС кожен із п'яти профілів вимірюється **10 разів** після двох прогрівальних запусків. Скрипти перевіряють узгодженість контрольних результатів. Після аналізу створюються підсумкові показники й шість SVG-графіків.

### Фактичні результати

| Платформа / профіль | Медіана часу запуску |
|---|---:|
| Windows x64 — Framework-dependent | 94,14 мс |
| Windows x64 — Native AOT | 46,45 мс |
| macOS ARM64 — Framework-dependent | 25,026 мс |
| macOS ARM64 — Self-contained | 25,045 мс |
| macOS ARM64 — Single-file | 23,553 мс |
| macOS ARM64 — ReadyToRun | 24,866 мс |
| macOS ARM64 — Native AOT | 4,087 мс |

Це результати **окремих експериментів**, а не безпосереднє порівняння швидкості комп'ютерів Windows і Mac. Для вказаного навантаження перевірена контрольна сума — `2A90B7E262F26092`. На перевіреній macOS ARM64 метрика `peak_working_set_bytes` повертала `0`; цей показник не можна трактувати як нульове використання оперативної пам'яті.

## 🖥️ Приклади роботи програми

```text
$ dotnet run --project src/OrderLab/OrderLab.csproj -c Release -- selftest
selftest=passed

$ dotnet run --project src/OrderLab/OrderLab.csproj -c Release -- smoke
ok=true
program=OrderLab
```

## Типові проблеми та їх вирішення

| Проблема | Що перевірити |
|---|---|
| `dotnet: command not found` | Встановити .NET 10 SDK і перевірити `dotnet --info` |
| Помилка Native AOT | Перевірити наявність Visual Studio C++ Build Tools (Windows) або Xcode Command Line Tools (macOS) |
| `publish_all.py` не підтримує ARM64 | На Mac ARM64 запустити `python3 scripts/publish_arm64.py` |
| `measure_arm64.py` повідомляє про відсутність збірки | Спочатку виконати `python3 scripts/publish_arm64.py` |
| Скрипт PowerShell не запускається | Перевірити політику виконання; за потреби дозволити запуск у поточному процесі: `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` |
| `peak_working_set_bytes=0` на Mac | Не інтерпретувати нуль як відсутність споживання пам'яті |


## Використані джерела

- [.NET — офіційна документація Microsoft](https://learn.microsoft.com/en-us/dotnet/)
- [.NET application publishing overview](https://learn.microsoft.com/en-us/dotnet/core/deploying/)
- [Native AOT deployment](https://learn.microsoft.com/en-us/dotnet/core/deploying/native-aot/)
- [C# — офіційна документація Microsoft](https://learn.microsoft.com/en-us/dotnet/csharp/)

