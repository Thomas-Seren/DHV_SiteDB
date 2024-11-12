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


class FlyingSite(object):
    def __init__(self, FlyingSiteXML: ET.Element, LocationXML: ET.Element):
        self.FlyingSiteXML = FlyingSiteXML
        self.LocationXML = LocationXML
        self.LocationType = int(location.find('LocationType').text)
        self.coordinates = LocationXML.find('CoordinatesText').text
        self.N, self.E = [elm.replace('°',' ').replace('"','').replace('\'',' ') for elm in self.coordinates.split('" ')]
        self.altitude = int(LocationXML.find('Altitude').text)
        self.HG = bool(LocationXML.find('Hanggliding').text)
        self.PG = bool(LocationXML.find('Paragliding').text)
        self.name = LocationXML.find('LocationName').text
        for string in '()-/,"':
            self.name = self.name.replace(string, '')
        replace_list2 = ('und', 'start', 'Start', 'Landung', 'landung', 'Schleppgelände', 'Schleppstrecke', 'Landeplatz',
                         )
        replace_list = {
            'Ost': 'O',
            'ost':'O',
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
        }
        for old in replace_list2:
            self.name = self.name.replace(old, '')
        for old, new in replace_list.items():
            self.name = self.name.replace(old, new)
        while '  ' in self.name:
            self.name = self.name.replace('  ', ' ')
        self.name =self.name.replace(' ', '_')
        self.Holder = FlyingSiteXML.find('DECertificationHolder').text
        self.Contact = FlyingSiteXML.find('SiteContact').text
        pass
    def __str__(self):
        return_str = f'{LocationTypes[self.LocationType-1]}_{self.name}   {self.N}    {self.E}   {self.altitude}  Test'
        return return_str


missing_region_assignment = {
    'Criesbach': 'Baden-Württemberg',
    'Waldlaubersheim': 'Rheinland-Pfalz',
    'Flugplatz Bösingen-Dunningen': 'Baden-Württemberg',
    'Flugplatz Anspach-Wehrheim': 'Hessen',
}


if __name__ == '__main__':

    NAT_ISO = 'DE'

    zip_file_path = f'dhvgelaende_dhvxml_{NAT_ISO.lower()}.zip'

    # Download the zip file from the internet if it doesn't exist in the target folder
    if not os.path.isfile(zip_file_path):
        url = 'https://service.dhv.de/dbfiles/managed/gelaendedaten/dhvxml/' + zip_file_path
        response = requests.get(url)

        # Check if the download was successful
        if response.status_code == 200:
            # Save the zip file to the target folder
            with open(zip_file_path, 'wb+') as f:
                f.write(response.content)

    # Create a file object for the zip file
    with open(zip_file_path, 'rb') as zf:
        # Create a zipfile object
        zip_buffer = io.BytesIO(zf.read())

    # Create a zipfile object
    with zipfile.ZipFile(zip_buffer) as zf:
        # List all files in the zip
        file_list = zf.namelist()

        # Find the XML file
        xml_file = next((file for file in file_list if file.endswith('.xml')), None)

        if xml_file:
            # Extract the XML file to a new buffer
            xml_buffer = zf.open(xml_file)

    # Parse the XML file
    tree = ET.parse(xml_buffer)
    root = tree.getroot()

    # Extract <FlyingSites> subelements
    flying_sites = root.findall('FlyingSites/FlyingSite')

    # Print the number of <FlyingSite> elements
    print(f"Number of <FlyingSite> elements: {len(flying_sites)}")

    # Iterate through the <FlyingSite> elements and print their data
    location_data = [[], [], []]
    location_str = [[], [], []]
    starts = []
    landing = []
    tow = []
    regions = []
    for site in flying_sites:
        # name = site.find('SiteName').text
        # # location = site.find('Location').text
        # print(f"Flying Site: {name} ")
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
        filename = f'DHV_{NAT_ISO}_{LocationTypes[ii]}.wpt'
        with open(filename, 'w+') as f:
            f.write('$FormatGEO\n')
            f.write('\n'.join(loc_str))

    print('\n'.join(regions))
    for ii, loc_dat in enumerate(location_data):
        print(LocationTypes[ii], len(loc_dat))

