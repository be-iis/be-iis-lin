import ctypes
import unittest
from unittest.mock import patch

from beiis_lin import gpio_irq
from beiis_lin.i2c_transport import I2CBytePipe, REG_APP_TX_COUNT, REG_APP_TX_DATA


class PollingTransportTest(unittest.TestCase):
    def test_receive_without_requesting_a_gpio(self):
        frame = bytes((2, 3, 1, 0, 0xAB))
        for gpio in (None, 6):
            with self.subTest(gpio=gpio), patch("beiis_lin.i2c_transport.SMBus"), patch.object(
                gpio_irq, "gpio_chips", side_effect=AssertionError("unexpected GPIO access")
            ):
                pipe = I2CBytePipe(irq_gpio=gpio)
                self.addCleanup(pipe.close)
                self.assertFalse(pipe.irq_info()["enabled"])
                with patch.object(pipe, "_read_reg", side_effect=[b"\x00", bytes([len(frame)]), frame]) as read_reg:
                    self.assertEqual(pipe.app_recv(instance=2, channel=3), (2, 3, b"\xab"))
                self.assertEqual([call.args for call in read_reg.call_args_list], [
                    (REG_APP_TX_COUNT, 1), (REG_APP_TX_COUNT, 1), (REG_APP_TX_DATA, len(frame)),
                ])


class GpioIrqAbiTest(unittest.TestCase):
    def test_linux_gpio_v2_struct_sizes(self):
        self.assertEqual(ctypes.sizeof(gpio_irq._GpioChipInfo), 68)
        self.assertEqual(ctypes.sizeof(gpio_irq._GpioV2LineRequest), 592)
        self.assertEqual(ctypes.sizeof(gpio_irq._GpioV2LineEvent), 48)
        self.assertEqual(ctypes.sizeof(gpio_irq._GpioV2LineValues), 16)

    def test_linux_gpio_ioctl_numbers(self):
        self.assertEqual(gpio_irq.GPIO_GET_CHIPINFO_IOCTL, 0x8044B401)
        self.assertEqual(gpio_irq.GPIO_V2_GET_LINE_IOCTL, 0xC250B407)
        self.assertEqual(gpio_irq.GPIO_V2_LINE_GET_VALUES_IOCTL, 0xC010B40E)


if __name__ == "__main__":
    unittest.main()
