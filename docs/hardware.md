# Hardware and firmware

The two self-contained Arduino sketches target the ESP32-C6 Dev Module using Arduino-ESP32 **3.3.12**, which bundles ESP-IDF **5.5.5**. The original build notes record Arduino IDE **2.3.11**. The sketches depend on the Arduino core and its ESP-IDF and FreeRTOS libraries. A standalone ESP-IDF project is unnecessary. [Espressif core release](https://github.com/espressif/arduino-esp32/releases/tag/3.3.12)

## Board setup

1. In Arduino IDE, add `https://espressif.github.io/arduino-esp32/package_esp32_index.json` to **Additional Boards Manager URLs**. Install **esp32 by Espressif Systems**, version **3.3.12**.
2. Choose **ESP32C6 Dev Module**. Set **USB CDC On Boot → Enabled**, **CPU Frequency → 160 MHz**, **Flash Mode → DIO**, **Flash Size → 4 MB**, **Partition Scheme → Default**, **Core Debug Level → None**, and **Zigbee Mode → Disabled / default** (the recorded FQBN uses `ZigbeeMode=default`).
3. Open and verify each sketch separately. Upload [the transmitter sketch](../firmware/transmitter/esp32_c6_tx/esp32_c6_tx.ino) to TX and [the receiver sketch](../firmware/receiver/esp32_c6_rx/esp32_c6_rx.ino) to RX only if programming is needed. Identify each board's native USB port by unplugging it. Already programmed boards can be moved to another laptop with their existing firmware.
4. Position the boards with a clear line of sight, approximately 2 m apart as in the documented link check. Keep the internal PCB antennas clear, maintain fixed orientations and heights, and keep the chair in the sensing area through all phases. Connect TX to USB power and RX to a native USB data port on the laptop. Sit or walk between the boards. For EMPTY, keep the participant outside the region and the operator behind RX.

### Arduino CLI equivalent

Start from the repository root with Arduino CLI installed. Replace the example ports before uploading. The compile commands can run with both boards disconnected.

```powershell
$index = 'https://espressif.github.io/arduino-esp32/package_esp32_index.json'
arduino-cli core update-index --additional-urls $index
arduino-cli core install esp32:esp32@3.3.12 --additional-urls $index
$fqbn = 'esp32:esp32:esp32c6:CDCOnBoot=cdc,CPUFreq=160,FlashMode=dio,FlashSize=4M,PartitionScheme=default,DebugLevel=none,ZigbeeMode=default'
arduino-cli compile --fqbn $fqbn firmware/transmitter/esp32_c6_tx
arduino-cli compile --fqbn $fqbn firmware/receiver/esp32_c6_rx

$txPort = 'COM4'
$rxPort = 'COM5'
arduino-cli upload --fqbn $fqbn --port $txPort firmware/transmitter/esp32_c6_tx
arduino-cli upload --fqbn $fqbn --port $rxPort firmware/receiver/esp32_c6_rx
```

### Serial diagnostics

Close Arduino Serial Monitor before starting Python. Use the native USB Serial/JTAG CDC connector on boards that also have a UART bridge. Changing laptops or reconnecting cables can change the COM number.

```powershell
.\.venv\Scripts\python.exe -m serial.tools.list_ports -v
.\.venv\Scripts\python.exe check_esp32.py --port $rxPort --baud 921600 --seconds 10
```

At startup both sketches print `#` status lines. TX reports peer sends and delivery, and RX reports CSI counts and USB or queue drops. If no CSI appears, verify that each board has the correct role, TX stays powered, the detected RX port belongs to the native USB interface, and no other tool holds the port.

The firmware uses fixed locally administered station addresses as peer constants. They identify a logical pair and are independent of the boards' factory MACs. Operate a single pair in the same area to avoid address collisions.
