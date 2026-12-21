import re

with open('index.html', 'r', encoding='utf-8') as f:
    content = f.read()

labels = {
    'Icons/Ship/JUMP_stby.png': 'JUMP',
    'Icons/Ship/CRUISE_stby.png': 'CRUISE',
    'Icons/Ship/SILENT.png': 'SILENT',
    'Icons/Ship/GEAR.png': 'GEAR',
    'Icons/Ship/CARGO_SCOOP.png': 'SCOOP',
    'Icons/Ship/LIGHT.png': 'LIGHTS',
    'Icons/Ship/NIGHT_VISION.png': 'VISION',
    'Icons/Mode/PANEL_TARGET.png': 'TARGET',
    'Icons/Mode/PANEL_SHIP.png': 'SYSTEM',
    'Icons/Mode/PANEL_COM.png': 'COMMS',
    'Icons/Mode/MODE_GAL_on.png': 'GAL MAP',
    'Icons/Mode/MODE_SYS_on.png': 'SYS MAP',
    'Icons/Target/TARGET_NEXT.png': 'NEXT TGT',
    'Icons/Target/TARGET_PREV.png': 'PREV TGT',
    'Icons/Target/TARGET_HOSTILE_NEXT.png': 'HOSTILE',
    'Icons/Target/TARGET_THREAT_ALERT.png': 'THREAT',
    'Icons/Target/TARGET_SUB_NEXT.png': 'SUB-TGT',
    'Icons/PIP/WEP_max.png': 'WEP MAX',
    'Icons/PIP/SYS_max.png': 'SYS MAX',
    'Icons/PIP/ENG_max.png': 'ENG MAX',
    'Icons/Ship/FLIGHT.png': 'ASSIST',
    'Icons/Ship/HARDPOINTS.png': 'WEAPONS',
    'Icons/Countermeasures/SHIELD_CELL.png': 'SHIELD',
    'Icons/Countermeasures/CHAFF.png': 'CHAFF',
    'Icons/Countermeasures/HEAT_SINK.png': 'HEAT SINK',
    'Icons/Countermeasures/ECM.png': 'ECM',
    'Icons/Map/UP_dbl.png': 'UP',
    'Icons/Map/DOWN_dbl.png': 'DOWN',
    'Icons/Map/LEFT_bl.png': 'LEFT',
    'Icons/Map/RIGHT_bl.png': 'RIGHT',
    'Icons/Map/ZOOM_IN_bl.png': 'ZOOM IN',
    'Icons/Map/ZOOM_OUT_bl.png': 'ZOOM OUT',
    'Icons/Map/PITCH_1_dbl.png': 'PITCH UP',
    'Icons/Map/PITCH_2_dbl.png': 'PITCH DN',
    'Icons/Map/YAW_1_dbl.png': 'YAW LEFT',
    'Icons/Map/YAW_2_dbl.png': 'YAW RIGHT',
    'Icons/FSS/IN.png': 'FSS IN',
    'Icons/FSS/OUT.png': 'FSS OUT',
    'Icons/FSS/SCAN.png': 'SCAN',
    'Icons/FSS/TUNE_LEFT.png': 'TUNE L',
    'Icons/FSS/TUNE_RIGHT.png': 'TUNE R',
    'Icons/Mode/MODE_CAM_off.png': 'CAMERA',
    'Icons/Cam/CAM_NEXT.png': 'NEXT CAM',
    'Icons/Cam/CAM_PREV.png': 'PREV CAM',
    'Icons/Cam/FREE_CAM.png': 'FREE CAM'
}

def repl(m):
    icon_src = m.group(1)
    label = labels.get(icon_src, '')
    if 'tab' in m.group(0):
        label = 'BOOST'
    
    return f'<img src="{icon_src}"><span>{label}</span></div>'

content = re.sub(r'<img src="(.*?)"></div>', repl, content)

with open('index.html', 'w', encoding='utf-8') as f:
    f.write(content)
