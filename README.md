# FinalProjectURP5560_Hilbrant
This is the python toolbox and ArcGIS project for my final project of URP 5560. Here I use a python toolbox and python script to download data, process data, and characterize the change in NDVI pre and post wildfire in regards to slope and aspect.
## Use of AI: 
AI was used to (partially) generate and debug both the data download script and the Python toolbox files. Snippets of conversations are attached to this document to show the original responses provided by AI. Additionally, both files were written and edited in VS Code with access to GitHub Copilot. The inline suggestions were applied only when they made sense. This significantly reduced the number of errors caused by syntax, order, changing variable names, etc. The chat feature was used one time, when I got a error message, I thought it was related to the indent but that did not end up being the case. The chat did help me with a issue I did not notice however.
LLM Conversation screenshots can be found in the LLM Conversations folder in this repository. 
## How to Run Program
There are two scripts attached to this project they are meant to be run in this order
1. DataDownload.py
2. VegetationRecovery.pyt
### Data Download
DataDownload Notes: The data download script is used to download all raster files from Microsoft Planetary Computer. It requires the input of a shapefile containing the input of the wildfire. An example perimeter is attached to this project labelled "projextentpossible." This must be run four times after querying for the following sets of data. 
1. DEM in the correct location, it does not query by year but that is because of limitations in data.
2. Setinal Files Pre-Burn. Date range must be from a single year, close but before the burn date.
3. Setinal Files Immediatly post Burn: Date range must be from the year following the burn. The location must overlap the other setinal raster.
4. Setinal Files Longer after burn: This works best as the file closest to the present day. The location must overlap the other setinal raster.
The setinal files produce both a red and a near-infrared (NIR) band that is downloaded as two seperate rasters. To make things easier, these were renamed before the python toolbox analysis.
The rasters produce were too big to add to Github. It does take a while to download them so to mitgate that I also have a link to the rasters through cybox below:
https://iastate.box.com/s/u2y4x39z3sf4nekvwz72u7x1q72m5cv1
It is enabled to only be downloaded by people within Iowa State Unviersity
### Vegetation Recovery Toolbox
The Vegetation Recovery python toolbox contains four tools that are meant to be used together. This is the required order to run these tools.
Initial tools:
1. DEM Data Processing
- Inputs: DEM File, Fire Perimeter Shapefile
- Outputs: 3 types of rasters, each having a 2 versions: inside and outside the perimeter
- Split DEM by inside vs outside
- Slope inside and outside
- Aspect Inside and outside
2. NDVI Calculation
- Inputs: Red Band and NIR Band rasters from matching dates, Fire perimeter shapefile
- Outputs: NDVI raster for that year both inside and outside of the fire perimeter.
- This tool is meant to be run for each year (for this specific project 2020,2021,and 2026) Producing 2 rasters each year, one inside and one outside of the perimeter
3. Vegetation Recovery Analysis
  - Inputs: Three NDVI rasters, one preburn, one postburn, and one close to modern.
  - Outputs: Two difference in NDVI rasters, one showing the change in ndvi pre to post burn. The other showing the change from post burn to modern day.
  - This can be run a second time with the NDVI rasters tht have data outside the perimeter, that way the final results can be compared to each other.
4. Recovery Statistics Tool
- Inputs: Change in NDVI raster, Slope Raster, Aspect Raster
- Outputs: Two barplots, one polar projected showing change in NDVI based on aspect, the other normal barplot showing change based on slope. Each plot also is saved as a DBF table.
- This is meant to be run for both of the NDVI difference rasters created in tool 3. It can also be run for the rasters outside of the perimeter to compare the results to each other.

A image of the Modelbuilder window I used is also included within the files of this Respository.

