Обмін MAVLink між ArduPilot SITL і QGroundControl, автоматична місія, запис і аналіз телеметрії.

## Варіант 7

- Висота: 35 м
- Швидкість: 5 м/с
- Ціль: -35.3640732, 149.1640574
- Місія: Takeoff → Waypoint → Land

## Що потрібно

- Windows з Docker Desktop
- Інтернет (для карти в QGroundControl)

## Запуск

Команди виконуються в PowerShell з цієї папки.

1. Зупинити лабораторну №2, якщо вона працює:

   ```powershell
   docker stop fpv-coursework
   ```

2. Запустити:

   ```powershell
   docker compose up -d
   ```

3. Через 1–2 хвилини відкрити в браузері:
   - Gazebo: http://localhost:6081/vnc.html
   - QGroundControl: http://localhost:6082/vnc.html

У QGroundControl угорі зліва має з'явитися `Ready`.

## Політ

1. Q - Plan: додати Takeoff (35 м), Waypoint у точці цілі (35 м) і Land, натиснути Upload.
2. Q - Configure → Parameters: `WP_SPD` = 5.
3. Q - Fly: утримувати Start Mission 3 секунди.
4. Після посадки закрити вікно `Flight Plan complete`.
5. Q - Close → Yes, щоб записався файл `.tlog`.

Журнали з'являються в `logs/Telemetry`.

Новий політ: `docker compose up -d --force-recreate`

## Аналіз

```powershell
docker exec fpv-lab7-qgc python3 /lab/analysis/analyze.py
```

Результат (таблиця і 3 графіки) з'являється в `analysis/results`.

## Зупинка

```powershell
docker compose down
```

## Структура

- `docker-compose.yaml` – контейнери симуляції та QGroundControl
- `simulation/` – запуск Gazebo, ArduPilot SITL і MAVProxy
- `qgc/` – образ і налаштування QGroundControl
- `missions/` – план місії
- `analysis/` – скрипт аналізу
- `logs/` – журнали польотів
