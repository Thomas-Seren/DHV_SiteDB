import requests
import zipfile
import io
import xml.etree.ElementTree as ET
import os


LocationTypes = [
    'TO',
    'LD',
    'FL',
]

def replace_strings(input_string: str):
    if input_string is None:
        return ''
    output_string = input_string
    replace_list2 = (
        'und', 'Startplatz', 'start', 'Start', 'Landung', 'landung', 'Schleppgelände', 'Schleppstrecke', 'Landeplatz',
        'für', 'e.V.', 'e. V.', 'HG', 'GS'
    )
    replace_list = {
        'Ost': 'O',
        'ost': 'O',
        'West': 'W',
        'west': 'W',
        'Süd': 'S',
        'süd': 'S',
        'Nord': 'N',
        'nord': 'N',
        'ü': 'ue',
        'ä': 'ae',
        'ö': 'oe',
        'Ä': 'Ae',
        'Ö': 'Oe',
        'Ü': 'Ue',
        'ß': 'ss',
    }
    for old in replace_list2:
        output_string = output_string.replace(old, '')
    for old, new in replace_list.items():
        output_string = output_string.replace(old, new)

    output_string = ''.join(e for e in output_string if e.isalnum() or e == ' ')
    while '  ' in output_string:
        output_string = output_string.replace('  ', ' ')
    output_string = output_string.strip()
    output_string = output_string.replace(' ', '_')
    return output_string

class FlyingSite(object):
    def __init__(self, FlyingSiteXML: ET.Element, LocationXML: ET.Element):
        self.FlyingSiteXML = FlyingSiteXML
        self.LocationXML = LocationXML
        self.LocationType = int(LocationXML.find('LocationType').text)
        self.coordinates = LocationXML.find('CoordinatesText').text
        self.N, self.E = [elm.replace('°',' ').replace('"','').replace('\'',' ') for elm in self.coordinates.split('" ')]
        self.altitude = int(LocationXML.find('Altitude').text)
        self.HG = LocationXML.find('Hanggliding').text == 'true'
        self.PG = LocationXML.find('Paragliding').text == 'true'
        self.HGPG = ''
        if self.HG != self.PG:
            if self.HG:
                self.HGPG = 'HG_'
            else:
                self.HGPG = 'PG_'
        self.name = replace_strings(LocationXML.find('LocationName').text)
        self.Municipality = replace_strings(LocationXML.find('Municipality').text)
        self.Holder = replace_strings(FlyingSiteXML.find('DECertificationHolder').text)
        self.SiteName = replace_strings(FlyingSiteXML.find('SiteName').text)

        self.Contact = FlyingSiteXML.find('SiteContact').text
        self.region = replace_strings(LocationXML.find('Region').text)
        if self.name == '':
            if self.Municipality == '':
                self.name = self.SiteName
            else:
                self.name = self.Municipality
        pass
    def __str__(self):
        return_str = f'{LocationTypes[self.LocationType-1]}_{self.HGPG}{self.name}   {self.N}    {self.E}   {self.altitude}  {self.SiteName}-{self.Municipality}'
        return return_str


missing_region_assignment = {
    'Criesbach': 'Baden-Württemberg',
    'Waldlaubersheim': 'Rheinland-Pfalz',
    'Flugplatz Bösingen-Dunningen': 'Baden-Württemberg',
    'Flugplatz Anspach-Wehrheim': 'Hessen',
}

def zip_name(NAT_ISO: str = 'DE'):
    return f'dhvgelaende_dhvxml_{NAT_ISO.lower()}.zip'

def download_zip(*args, **kwargs):
    zip_file = zip_name(*args, **kwargs)
    if not os.path.isfile(zip_file):
        url = 'https://service.dhv.de/dbfiles/managed/gelaendedaten/dhvxml/' + zip_file
        response = requests.get(url)
        if response.status_code == 200:
            with open(zip_file, 'wb+') as f:
                f.write(response.content)

def read_xml(NAT_ISO: str = 'DE'):
    download_zip(NAT_ISO=NAT_ISO)
    with open(zip_name(NAT_ISO=NAT_ISO), 'rb') as zf:
        zip_buffer = io.BytesIO(zf.read())
    with zipfile.ZipFile(zip_buffer) as zf:
        file_list = zf.namelist()
        xml_file = next((file for file in file_list if file.endswith('.xml')), None)
        xml_buffer = zf.open(xml_file)

    tree = ET.parse(xml_buffer)
    root = tree.getroot()

    flying_sites = root.findall('FlyingSites/FlyingSite')


    location_data = [[], [], []]
    location_str = [[], [], []]
    regions = []
    for site in flying_sites:
        locations = site.findall('Location')
        for location in locations:
            LocationType = int(location.find('LocationType').text)
            region = location.find('Region').text
            if region is None:
                if site.find('SiteName').text not in missing_region_assignment:
                    print('not assigned')
                    print(site.find('SiteName').text)
                    print(location.find('LocationName').text)
            elif region not in regions:
                regions.append(region)

            location_data[LocationType-1].append(FlyingSite(site, location))
            location_str[LocationType-1].append(str(location_data[LocationType-1][-1]))
            pass

    for ii, loc_str in enumerate(location_str):
        if len(loc_str)>0:
            filename = f'DHV_{NAT_ISO}_{LocationTypes[ii]}.wpt'
            with open(filename, 'w+') as f:
                f.write('$FormatGEO\n')
                f.write('\n'.join(loc_str))


if __name__ == '__main__':
    for NAT_ISO in ('DE', 'FR', 'AT', 'CH', 'IT'):
        read_xml(NAT_ISO=NAT_ISO)




