"""Run with photobooth-app/.venv/bin/python from photobooth-app/."""
import threading
import unittest
from unittest.mock import Mock
from uuid import uuid4

import photobooth.application  # Initialize modules in the application entry point order.
from photobooth.services.processor.image import JobModelImage


class SyncTests(unittest.TestCase):
    def setUp(self):
        job = self.job = JobModelImage.__new__(JobModelImage)
        job._configuration_set = Mock()
        job._configuration_set.jobcontrol.countdown_capture = 2
        job._job_identifier = uuid4()
        job._display_lock = threading.Lock()
        job._display_ready = threading.Event()
        job._waiting_for_display = True

    def test_only_one_matching_signal(self):
        job = self.job
        self.assertFalse(job.confirm_display(str(uuid4())))
        self.assertFalse(job._display_ready.is_set())
        self.assertTrue(job.confirm_display(str(job._job_identifier)))
        self.assertFalse(job.confirm_display(str(job._job_identifier)))
        job.on_exit_counting()

    def test_timeout_rejects_late_confirmation(self):
        job = self.job
        job._display_ready.wait = Mock(return_value=False)
        with self.assertRaises(TimeoutError):
            job.on_exit_counting()
        self.assertFalse(job.confirm_display(str(job._job_identifier)))


if __name__ == "__main__":
    unittest.main()
