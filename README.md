This RPi Zero W bonnet is designed to be connect to the two ten64 headers.

There is a RPi Zero W<->level shifter<->ten64 jtag header. The header is a 10-pin, 1.27mm pitch ARM Cortex JTAG debug header, operating at 1.8V

There is a RPi Zero W<->ten64 GPIO header which has the console and control pins (power, reset, admin).

There is a 12V to 5V supply for the RPi from the front panel 12V supply.

The remaining ten64 GPIO headers are broken out into:
 * Header for connecting to a ubox GPS receiver which is a 5 pin 2.54mm header
   - PPS
   - TXD
   - RXD
   - GND
   - VCC

 * System I2C bus
 * Peripheral I2C bus


