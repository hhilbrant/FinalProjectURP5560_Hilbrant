# Holly Hilbrant , hilbrant@iastate.edu
# Date:		December 15th, 2026
# Version:	Python 3.13.13
# Purpose:	This script downloads NDVI and DEM data from Microsoft Planetary Computer based 
# on the specified fire perimeter and date range. This is the third iteration of this script.
# for Setinal data it downloads the red and NIR bands, for DEM it just downloads the raster as is.

# AI Usage Note: This first iterations of this script were written with AI and copies of that conversation are availiable
# as a pdf in this Github Page. This script was edited within VS Code with access to Github Copilot assistance. 
# The chat was not used but inline suggestions were considered.

#======== Imports ========

# The following libraries are require to run this script. If you do not have them,
# you must isntall them using pip or conda. I used:
# pip install geopandas planetary_computer pystac_client rioxarray numpy. 
# I did run this script in a arcgis environmnet through Vs Code. Not through Arcgis directly.
# This script takes a while to run, so I also included all the inputs on the github page so the toolbox can be run without this

import os
import traceback
from time import perf_counter
import numpy as np
import geopandas as gpd
import planetary_computer
import pystac_client
import rioxarray as rxr

# ============= Helper Functions =============

def create_search_bbox(gdf, buffer_dist):
    """
    Creates an internal buffer around the fire perimeter
    and returns WGS84 bounding coordinates. 
    Intended to to keep the search area within the fire perimeter.
    """

    utm = gdf.estimate_utm_crs() #Finds the utm projection at this location
    fire_utm = gdf.to_crs(utm) #projects the fire perimeter to that utm

    interior = fire_utm.buffer(-buffer_dist) #shrinks the search distance to ___ meters inside

    if interior.is_empty.any():
        raise ValueError(
            "Buffer distance is too large. Polygon disappeared."
        )

    interior_geom = interior.union_all() #merges any seperated shapes into one object

    interior_wgs84 = gpd.GeoDataFrame( # convers to WGS84 projection
        geometry=[interior_geom],
        crs=utm
    ).to_crs(4326)

    return list(interior_wgs84.total_bounds)

print("Current directory is: "+ os.getcwd())

#======= Variables to change==========
"""Comment or uncomment when switching between the categories"""

category = "DEM" 
# category = "NDVI" 

# The date range is only used for NDVI but it will be ignored for DEM
year = 2026
start_date = f"{year}-01-01" # For NDVI Data Stick to one year
end_date = f"{year}-08-01"   # For NDVI Data Stick to one year

"""DEM data is more limited, so date ranging really limits the ability to find data"""

fire_shp = "projextentpossible.shp" # Relative path to the fire perimeter shapefile,
#                                     shapfile should be in the current working directory

fire_perm_buffer = 1000 # Buffer distance in meters

collection = "3dep-seamless" #For DEM data
# collection = "sentinel-2-l2a" #For NDVI data

# output_raster = f"BurnArea_{year}_NDVI.tif" #Output raster file name, should be in the current working directory
output_raster = ("BurnArea_DEM.tif") #Output raster file name, should be in the current working directory

selected_scene = "T13TDE" #This correlates to a specific locaytion so the saved raster matches over different years
max_cloud = 30

#==== Start of Proccessing, should not be modified below this line =======
start = perf_counter()

try:

    print("Loading fire perimeter...")
    print(fire_shp)

    gdf = gpd.read_file(fire_shp)

    print("Creating search bbox...")
    bbox = create_search_bbox(
        gdf,
        fire_perm_buffer
    )

    print("Bounding box:")
    print(bbox)

    print("Connecting to Planetary Computer...")

    catalog = pystac_client.Client.open(
        "https://planetarycomputer.microsoft.com/api/stac/v1",
        modifier=planetary_computer.sign_inplace
    )

    # ======= Search =========

    # NDVI and DEM require different search parameters, so they are handled separately below.
    if category == "NDVI":

        search = catalog.search( #searches the collecction for tiles that match the criteria 
            collections=[collection],
            bbox=bbox,
            datetime=f"{start_date}/{end_date}",
            query={
                "eo:cloud_cover":
                {"lt": max_cloud}
            }
        ) 

    elif category == "DEM": #this is much less extensive but there is limited data for DEM

        search = catalog.search(
            collections=[collection],
            bbox=bbox
        )

    else:
        raise ValueError(
            f"Unknown category: {category}"
        )

    items = list(search.items())

    print(
        f"Found {len(items)} scene(s)"
    )

    if len(items) == 0:
        raise RuntimeError(
            "No scenes found."
        )

#===== Alternate Proccessing: Download first scence but do not clip or calculate NDVI. ===

    for item in items:

        scene_id = item.id

        print()
        print(f"Processing: {scene_id}")

        try:
            # ======NDVI ======

            if category == "NDVI":

                if selected_scene in scene_id:
                    print("Scene matched selected scene.")

                    item = planetary_computer.sign(item) #signs the file so that it is able to be fetched

                    red_href = item.assets["B04"].href #finds the red band
                    nir_href = item.assets["B08"].href #finds the NIR band

                    print("Opening bands...")
                    print("Red")

                    red = ( #Creates split raster
                        rxr.open_rasterio(
                            red_href,
                            masked=True
                        )
                        .squeeze()
                    )
                    print("NIR")

                    nir = ( #creates split raster
                        rxr.open_rasterio(
                            nir_href,
                            masked=True
                        )
                        .squeeze()
                    )

                    print("Saving Red band...")
                    red = red.astype(np.float32) 
                    red = red.rio.write_nodata(np.nan, encoded=True) #nan required to keep nodata   
                    red.rio.to_raster(
                        f"{scene_id}_Red.tif",
                        compress="LZW"
                    )

                    print(f"Saved Red band to:\n{scene_id}_Red.tif")

                    print("Saving NIR band...")
                    nir = nir.astype(np.float32)
                    nir = nir.rio.write_nodata(np.nan, encoded=True) #nan required to keep nodata
                    nir.rio.to_raster(
                        f"{scene_id}_NIR.tif",
                        compress="LZW"
                    )

                    print(f"Saved NIR band to:\n{scene_id}_NIR.tif")

                    break # It only downloads the first matching scene, to reduce processing time and repeat downloads.
                else:
                    print("Scene did not match selected scene. Skipping.")

            else:
                print("Downloading DEM data...")
                Dem_href = (
                    item.assets["data"].href
                )

                print("DEM URL:")
                print(Dem_href)

                dem = (
                    rxr.open_rasterio(
                        Dem_href,
                        masked=True
                    )
                    .squeeze()
                )

                print("Saving DEM...")
                dem.rio.to_raster(
                    output_raster,
                    compress="LZW"
                )
                print(f"Saved DEM to:\n{output_raster}")
                break #only process the first scene

        except Exception as e:
            print(f"Failed scene: {scene_id}: {type(e)._name_} - {e}")
            traceback.print_exc()
        finally:
            print(f"Finished processing scene: f{scene_id}")

except Exception:
    print("FATAL ERROR")
    traceback.print_exc()

finally:
    print("Data downloaded, change variable to download next file")

