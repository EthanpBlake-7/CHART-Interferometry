# CHART Interferometry

Code for connecting two or more CHART (Completely Hackable Amateur Radio Telescope) receivers as an interferometer at 1420 MHz, the 21 cm hydrogen line. It runs on a Raspberry Pi with two RTL-SDR V3 dongles that share one clock.

I tested it in the field at Winona State University on August 4–7, 2026. The full write-up, including what went wrong, is in [CHART_Interferometry.pdf](CHART_Interferometry.pdf).

## Results

- The best capture correlated at lag zero in all 59 half-second chunks, with a median detection ratio of 19.6 (max 28.98).
- The cross spectrum of that capture sits about 3.3 times above a noise floor made by shifting one antenna's data by one second.
- This shows the two receivers are locked together and correctly aligned. It does not yet show that the shared signal came from the sky.

![Cross spectrum](figures/cross_spectrum.png)

## Hardware

- 2 RTL-SDR V3 dongles with the clock modification (one controller, one receiver)
- 2 sets of standard CHART equipment (horns, amplifiers, SMA cables)
- A powered USB hub
- A Raspberry Pi

The clock modification follows the [RTL-SDR Blog V3 user guide](https://www.rtl-sdr.com/rtl-sdr-blog-v-3-dongles-user-guide/), feature 3. On the receiver dongle, remove the 0 ohm resistor and bridge the clock pads. On the controller, bridge the pads but keep the resistor. Then connect the grounds and the clock lines. With more than two dongles, use one controller and make the rest receivers.

## Setup

Install the dependencies on the Pi:

```bash
sudo apt update && sudo apt full-upgrade -y && sudo apt install -y git \
  gnuradio soapysdr-module-rtlsdr soapysdr-tools rtl-sdr \
  python3-matplotlib python3-pytest
echo 'SUBSYSTEMS=="usb", ATTRS{idVendor}=="0bda", ATTRS{idProduct}=="2838", MODE:="0666"' | sudo tee /etc/udev/rules.d/rtl-sdr.rules
echo 'blacklist dvb_usb_rtl28xxu' | sudo tee /etc/modprobe.d/rtlsdr.conf
(sudo modprobe -r dvb_usb_rtl28xxu || true)
```

Set the serial numbers. Plug in the controller alone and run:

```bash
rtl_test
rtl_eeprom -d 0 -s 00000101
rtl_test
```

Then plug in the receiver with the controller still connected. After the clock modification, the receiver has no oscillator of its own and will not show up alone. It appears with its factory serial, 00000001. Set it with `rtl_eeprom -d <n> -s 00000102`. A final `rtl_test` should list both devices.

If `rtl_test` reports "No supported devices found," unplug and replug the hub's power and the dongles, testing after each step. The hub can take a few tries.

## Running

Capture 30 seconds from both receivers:

```bash
python capture.py --source rtl --seconds 30
```

Defaults: `sample_rate = 2.048e6`, `seconds = 1`, `source = 'sim'`, `center_freq = 1419.99e6`, `gain = 40.0`, `biastee = True`. Serials are found automatically.

Each receiver prints its sample count and variance:

```
61440000 samples, var 0.0074235
61440000 samples, var 0.0068579
```

- A variance near 0.000065 means the dongle is connected but hearing nothing.
- Above about 0.1, the receiver clips.
- Around 0.005 to 0.008 is a good capture.
- On a clean capture the two variances should be close to each other.

Then run `correlate.py` on the capture. The dip at the center frequency is an artifact of mean subtraction, not a detection.

## Lessons from the field test

- **Write 8-bit samples.** Writing 32-bit floats made the SD card fall behind, and the radio silently dropped whole 131,072-sample buffers. Switching to 8-bit cut dropped buffers from 38–57 per capture to 0–2.
- **Correct the DC offset.** SoapyRTLSDR adds a 0.6 offset to 8-bit samples. Adding it back before normalizing raised one capture's correlation ratio from 3.8 to 52.7.
- **Check the center frequency.** A checker now reads it from each capture's metadata file, because a stale default once had me recording at 1575 MHz.
- **Keep test transmitters weak.** At −3.2 dBm and above, the signal generator clipped both receivers. At −32.7 dBm it was visible without disturbing the correlation.

## Acknowledgements

Thanks to Dr. Maddie Wade (Kenyon College) for advising, Dr. Paula Turner for help with the clock modification, and Dr. Adam Beardsley (Winona State University) for hosting the field test. This work adapts the CHART project's capture and analysis code for two receivers.
