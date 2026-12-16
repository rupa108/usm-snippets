# -*- coding: utf-8 -*-
"""Converts org.json objects to Python lists and dicts."""
from org.json import JSONArray, JSONObject

def json_array_to_list(json_array): #type: (json_array: org.json.JSONArray) -> list
    """Recursively converts a java json array to a python list
    """
    result = []
    for val in json_array:
        if isinstance(val, JSONArray):
            result.append(json_array_to_list(val))
        elif isinstance(val, JSONObject):
            result.append(json_obj_to_dict(val))
        else:
            result.append(val)
    return result

def json_obj_to_dict(json_obj):  #type: (json_obj: org.json.JSONObject) -> dict
    """Recursively converts a java json object to a python dict
    """
    result = {}
    for k in json_obj.keys():
        val = json_obj.get(k)
        if isinstance(val, JSONArray):
            result[k] = json_array_to_list(val)
        elif isinstance(val, JSONObject):
            result[k] = json_obj_to_dict(val)
        else:
            result[k]= val
    return result
