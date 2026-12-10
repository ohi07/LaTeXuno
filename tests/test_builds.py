# Copyright 2026 Abdur Rahman Ohi
# SPDX-License-Identifier: Apache-2.0
import os
import sys
import tempfile
import threading
import unittest
from pathlib import Path
import builds

class BuildTests(unittest.TestCase):
    def test_cancel(self):
        with tempfile.TemporaryDirectory() as t:
            event=threading.Event()
            timer=threading.Timer(.4,event.set)
            timer.start()
            try:
                _,_,reason=builds.execute([sys.executable,"-c","import time;time.sleep(30)"],t,os.environ,event)
                self.assertEqual(reason,"cancelled")
            finally:
                timer.cancel()

    def test_timeout(self):
        with tempfile.TemporaryDirectory() as t:
            _,_,reason=builds.execute([sys.executable,"-c","import time;time.sleep(30)"],t,os.environ,timeout=.2)
            self.assertEqual(reason,"timeout")

    def test_registry(self):
        p=Path("example")
        event=builds.reserve(p)
        try:
            with self.assertRaises(ValueError):
                builds.reserve(p)
            self.assertTrue(builds.cancel(p))
            self.assertTrue(event.is_set())
        finally:
            builds.release(p)

    def test_diagnostics(self):
        self.assertEqual(builds.diagnostics("./main.tex:7: Undefined control sequence.")[0]["line"],7)
