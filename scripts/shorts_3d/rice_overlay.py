def draw(data,put,note):
    e=data['events']
    note(91,135,540,1430,'REPLAY')
    note(331,384,540,1440,'SPRING UNDER TENSION','91EFFF')
    put(350,445,'Note',r'{\an7\move(250,1125,250,1250,100,1460)\bord0\shad0\c&H0091EFFF&\p1}m 0 0 l 10 0 10 38 23 38 5 60 -13 38 0 38{\p0}')
    note(data['cards'][9]['first'],748,540,1540,'WATER   ~100°C','FFE280')
    note(e['water_low'],930,540,1440,'POT BASE HEATING','80C6FF')
    put(826,930,'Note',r'{\an7\pos(340,1500)\bord0\shad0\c&H003D342C&\p1}m 0 0 l 400 0 400 18 0 18{\p0}')
    put(826,930,'Note',r'{\an7\pos(340,1500)\bord0\shad0\c&H004599FF&\fscx10\t(0,2700,\fscx100)\p1}m 0 0 l 400 0 400 18 0 18{\p0}')
    note(e['main_up'],1139,540,1440,'CONTACT OPEN','BDFF70')
    note(1321,1539,275,1320,'BOILING','FFE280')
    note(1384,e['prediction_release_B']-1,787,1320,'HOTTER','80C6FF')
    note(e['prediction_release_B'],1539,787,1320,'RELEASED','BDFF70')
