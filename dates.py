# -*- coding: utf-8 -*-
"""Date calculation and validity (validfrom/validto) helpers."""
from java.util import GregorianCalendar, Calendar
from java.sql import Timestamp


def calc_date(reference_date, years=None, months=None, days=None, minutes=None, seconds=None, convert=True):
    """
    Helper function to calculate a date starting from a reference date. Typical examples:

    1) yesterday
    >>> today = VM.getFunctionProvider().getCurrentDate()
    >>> yesterday = calc_date(today, days=-1)
    2) tomorrow
    >>> today = VM.getFunctionProvider().getCurrentDate()
    >>> tomorrow = calc_date(today, days=1)
    3) Five minutes ago
    >>> now = VM.getFunctionProvider().getCurrentTimestamp()
    >>> five_minutes_ago = calc_date(now, minutes=-5)

    Args:
        reference_date (java.sql.Date, java.sql.Timestamp): The date from where the calculation starts
        years (int): Distance in years
        months (int): Distance in months
        days (int): Distance in days
        minutes (int): Distance in minutes
        seconds (int): Distance in seconds
        convert (bool): converts output java.sql.Timestamp if True

    Returns:
        (java.util.Date) if convert==False
        (java.sql.Timestamp) if convert==True
    """
    calendar = GregorianCalendar()
    calendar.setTime(reference_date)
    if years:
        calendar.add(Calendar.YEAR, years)
    if months:
        calendar.add(Calendar.MONTH, months)
    if days:
        calendar.add(Calendar.DATE, days)
    if minutes:
        calendar.add(Calendar.MINUTE, minutes)
    if seconds:
        calendar.add(Calendar.SECOND, seconds)

    result = calendar.getTime()

    if convert:
        result = Timestamp(result.getTime())

    return result


def is_valid(bo, when=None, validto_name="validto", validfrom_name="validfrom"):
    # type: (bo:ApiBObject, when:Date, validto_name:str, validfrom_name:str) -> bool
    """
    Checks if given BO is in the validity window "validfrom to validto".
    The check date defaults to "now". This can be overwritten with the "when" argument.

    Arguments:
        bo: The BO to check.
        when: Optional date as check reference.
        validto_name: Name of the validto attribute.
        validfrom_name: Name of the validfrom attribute.
    """
    f_validto = bo.getBOField(validto_name)
    f_validfrom = bo.getBOField(validfrom_name)
    t_validto = f_validto.getType()
    t_validfrom = f_validfrom.getType()
    q_list = []
    for field_name, cmp_oper, datetime_value in (validfrom_name, "<=", when), (validto_name, ">=", when):
        field = bo.getBOField(field_name)
        date_type = field.getType()

        if datetime_value is None:
            if date_type == 'java.sql.Timestamp':
                compare_value = "currentTimeStamp()"
            else:
                compare_value = "currentDate()"
        else:
            compare_value = str(when)

        q_list.append("%s %s %s" % (field_name, cmp_oper, compare_value))

    match_condition = ' && '.join(q_list)

    return bo.matchCondition(match_condition)		
	
def set_validto(bo, validto_date=None, validto_name="validto", validfrom_name="validfrom"): #type: (bo: ApiBObject, validto_date: Date, validto_name: str, validfrom_name: str) -> ApiBObject
    """
    Utility for setting validto.
    Calculates the propper value for validto if not provided.
    Makes sure validto will not be set to a date before validfrom.
    """
    f_validto = bo.getBOField(validto_name)
    t_validto = f_validto.getType()

    if validto_date is None:
        if t_validto == 'java.sql.Timestamp':
            now = VM.getFunctionProvider().getCurrentTimestamp()
            validto_date = calc_date(now, days=-1, convert=True) # type: Timestamp
        else:
            today = VM.getFunctionProvider().getCurrentDate()
            validto_date = calc_date(today, days=-1) # type: Date

    bo.getBOField(validto_name).setValue(validto_date)

    f_valid_from = bo.getBOField(validfrom_name)
    validfrom_date = f_valid_from.getValue()
    if validto_date.before(validfrom_date):
        f_valid_from.setValue(validto_date)

    return bo
