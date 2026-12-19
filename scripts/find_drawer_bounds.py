import xml.etree.ElementTree as ET

tree = ET.parse('drawer_ui_dump.xml')
root = tree.getroot()

for node in root.iter('node'):
    text = node.attrib.get('text', '')
    desc = node.attrib.get('content-desc', '')
    bounds = node.attrib.get('bounds', '')
    if 'Attendance: Present' in text or 'Showmiya' in text:
        print(f"Match: text='{text}', desc='{desc}', bounds='{bounds}'")
