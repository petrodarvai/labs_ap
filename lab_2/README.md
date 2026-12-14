Дрон у симуляції Gazebo та ArduPilot SITL, керування через ROS 2.
Дрон злітає на 2 м, зависає 10 с, летить до заданої точки й сідає.

## Варіант 7

- Зміщення: Δx = 5,8 м, Δy = 0,8 м
- Старт: (9,0; 9,0)
- Ціль: (3,2; 8,2)

## Що потрібно

- Windows з Docker Desktop

Усе інше (ROS 2 Humble, Gazebo Harmonic, ArduPilot SITL) встановлюється в Docker-образ автоматично.

## Запуск

Команди виконуються в PowerShell з цієї папки.

1. Зібрати образ і запустити симуляцію (перший раз довго):

   ```powershell
   docker compose up -d --build
   ```

2. Відкрити http://localhost:6080/vnc.html, натиснути Connect і зачекати 1–2 хвилини.

3. Зібрати пакет:

   ```powershell
   docker exec fpv-coursework bash -c "source /opt/ros/humble/setup.bash && source /opt/ardu_ws/install/setup.bash && cd /workspace/fpv_labs && colcon build --symlink-install --packages-select fpv_lab2"
   ```

4. Запустити політ:

   ```powershell
   docker exec -it fpv-coursework bash -c "source /opt/ros/humble/setup.bash && source /opt/ardu_ws/install/setup.bash && source /workspace/fpv_labs/install/setup.bash && ros2 run fpv_lab2 flight_test"
   ```

Якщо з'явиться `Vehicle is Not Armable`, зачекати 30 секунд і повторити крок 4.

## Зупинка

- Повернути дрон на старт: `docker restart fpv-coursework`
- Зупинити: `docker stop fpv-coursework`

## Структура

- `Dockerfile` – образ з ROS 2, Gazebo і ArduPilot
- `docker-compose.yaml` – запуск контейнера
- `start-fpv.sh` – запуск Gazebo, ArduPilot SITL і ROS 2
- `src/fpv_lab2/` – пакет ROS 2
- `src/fpv_lab2/fpv_lab2/handlers/moving_to_target.py` – політ до заданої точки
