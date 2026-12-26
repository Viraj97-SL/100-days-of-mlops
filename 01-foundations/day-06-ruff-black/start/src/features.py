import sys
import os
import json
def load( path ):
    with open( path ) as f: return json.load( f )
def is_night(hour) :
    threshold=22
    return hour>=22 or hour<=5
def data_file(name):
    return os.path.join( 'data' , name )
