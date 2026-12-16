# -*- coding: utf-8 -*-
"""Mutex and spin lock based on a lock BO type, see README."""
from dates import calc_date
from vm.tools.boa import pyBOT, PyBO
import uuid
from time import sleep
from contextlib import contextmanager

fp = VM.getFunctionProvider()


class ResourceBusyException(Exception):
    pass


class Mutex(object):
    """
    Synchronization mechanism based on the ideas of "Mutually Exclusive Locking".
    This can be used for restricting access to a ressource to one processing
    workflow or method. It is important to understand, that this does noc enforce anything.
    Every processing method has to implement checking the lock on it's own and react
    accordingly. e.g. abort if lock is busy.

    The methods Mutex.acquire() and Mutex.release() are public and may be used
    in complex scenarios howerver the recommended use of Mutex() is as context
    manager. This should be sufficiant for 99.9% of all cases.

    Usage:
    >>> with Mutex("MyAppLock") as lock_acquired:
    >>>     if lock_acquired:
    >>>         do_processing()

    Timeout (seconds):
    If the timeout is set in the constructor this overwrites all other timout
    settings:

    Global Timeout:
    Can be set via Mainparameter
    path = xconcurrency
    parameter = GlobalMutexTimeout
    defaults to 300 if Mainparameter is not set or does not exist.

    Individual Timeout:
    The timeout for each Mutex can be set by Mainparameter
    path = xconcurrency
    parameter pattern = Mutex{name}Timeout

    Transaction handling:
    Reading and writing lock information from an to the database is done in
    new transactions for ervery call, so that other processes acessing Mutex will
    always get current information.
    """

    main_param_path = "xconcurrency"
    main_param_global_timeout = "GlobalMutexTimeout"
    main_param_pattern =  "Mutex{name}Timeout"
    global_timeout_default = 300
    bo_type_name = "XMutexLock"

    def __init__(self, name, uuid=None, timeout=None):
        self.name = name
        self.uuid = uuid

        if timeout:
            self.timeout = timeout
        else:
            self.timeout = self._get_default_timeout()

    def _get_default_timeout(self):
        path = type(self).main_param_path
        param = type(self).main_param_pattern.format(name=self.name)
        tr = VM.createTransaction()
        timeout_sec = VM.getMainParameter(path, param, None, tr)

        if not timeout_sec:
            param = type(self).main_param_global_timeout

        timeout_sec = VM.getMainParameter(path, param, None, tr)
        tr.doCommit()
        if not timeout_sec:
            timeout_sec = type(self).global_timeout_default

        return timeout_sec

    def __enter__(self):
        return self if self.acquire() else None

    def __exit__(self, type, value, traceback):
        self.release()

    def acquire(self):
        """
        Public method. Acquire the lock.
        """
        result = None
        tr = VM.createTransaction()
        name = self.name
        my_uuid = uuid.uuid4().hex
        now = fp.getCurrentTimestamp()
        MutexLock = pyBOT(type(self).bo_type_name, tr=tr)
        lock = MutexLock.findFirst(mutexName=name) #type: PyBO["XMutexLock"]
        if not lock:
            lock = MutexLock.create(
                mutexName=name,
            )
            released = True
        else:
            released = lock.dateReleased is not None

        timeout = lock.dateTimeout
        if released or (timeout and timeout.before(now)):
            lock.uuid = my_uuid
            self.uuid = my_uuid
            lock.dateTimeout = calc_date(now, seconds=self.timeout)
            lock.dateAcquired = now
            lock.dateReleased = None

            tr.doCommit()

            result = my_uuid

        else:
            result = None

        return result

    def release(self):
        """
        Public method. Release the lock. The apropriate uuid must be set!
        """
        tr = VM.createTransaction()
        MutexLock = pyBOT(type(self).bo_type_name, tr=tr)
        now = fp.getCurrentTimestamp()
        if self.uuid:
            lock = MutexLock.findFirst(mutexName=self.name, uuid=self.uuid)
            if lock:
                lock.uuid = None
                self.uuid = None
                now = fp.getCurrentTimestamp()
                lock.dateReleased = now
                tr.doCommit()


def get_spin_lock(mutex_name, wait_timeout):
    """
    Continuously tries to get the lock for <wait_tiemout> seconds.
    If it can't be acquired during this time, raise ResourceBusyException.
    """
    mutex = Mutex(mutex_name)
    t = 0
    while True:
        uuid = mutex.acquire()
        if uuid:
            return uuid, mutex
        else:
            if t < wait_timeout:
                t +=1
                sleep(1)
            else:
                raise ResourceBusyException(mutex_name)


@contextmanager
def managed_spinlock(mutex_name, wait_timeout):
    """
    Use this as a contextmanager for obtaining a spin lock.

    Usage:
    >>> with managed_spinlock("MyLock", 300) as lock:
    >>>     do_something()

    """
    uuid = None
    mutex = None
    try:
        uuid, mutex = get_spin_lock(mutex_name, wait_timeout)
        yield uuid
    finally:
        if mutex:
            mutex.release()

#######################################################################
