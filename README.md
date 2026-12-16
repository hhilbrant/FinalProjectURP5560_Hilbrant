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


