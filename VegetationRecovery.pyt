# Holly Hilbrant , hilbrant@iastate.edu
# Date:		December, 2026
# Version:	Python 3.13.13
# Purpose:	This script is a python toolbox to analyze vegetation recovery in related to Slope and Aspect.

# AI Usage note: This script was written in vscode with access to Github copilot. Inline suggestions were occasionally accepted. 
# The built-in chat function was used one time at the end to check for any remaining bugs or unused variables. 

# Tool NDVI -> Calculates NDVI and creates rasters with layer inside and outside of Fire perimeter
# Tool DEM -> Creates rasters within and outside of fire perimeter and Creates slope and aspect layers
# Tool VegDiff -> Finds the change in NDVI between NDVI rasters of different Years
# Tool Plots -> Creates Barplots to show the change in NDVI based on slope and aspect, also saves data to dbf file

from time import perf_counter
import traceback
import arcpy
import matplotlib.pyplot as plt
from arcpy.sa import *
import numpy as np

def reference_raster(reference):
        arcpy.env.snapRaster = reference
        arcpy.env.cellSize = reference
        arcpy.env.extent = reference
        arcpy.env.outputCoordinateSystem = arcpy.Describe(reference).spatialReference
        """arcpy.Describe is required above, otherwise I was getting string errors
          because of 'parameters as text'"""


#======= Toolbox and Tool Classes =======
class Toolbox:
    def __init__(self):
        self.label = "Post-Fire Vegetation Toolbox"
        self.alias = "VegRecovery"

        self.tools = [ToolNDVI, ToolDEM, ToolVegDiff, ToolPlots]

class ToolNDVI:
    def __init__(self):
        self.label = "NDVI Calculation"
        self.description = "Processes exported Setinel bands to calculate NDVI and clip to fire perimeter."
    def getParameterInfo(self):
        """Define the tool parameters."""

        #==== Input Parameters for the tool ==== 
        """The fire perimeter feature class was downloaded from the internet, 
            it is provided for this specific fire example. Any polygon feature class could be used as a substitute """
        param0 = arcpy.Parameter(       
            displayName="Input Fire Perimeter",
            name="input_fire_perimeter",
            datatype="DEFeatureClass",
            parameterType="Required",
            direction="Input"
        )
        """The red and NIR bands were downloaded from the Microsoft Planetary Computer using the DataDownload.py script."""
        param1 = arcpy.Parameter(
            displayName="Red Band Raster",
            name="RedBandRaster",
            datatype="DERasterDataset",
            parameterType="Required",
            direction="Input"
        )

        param2 = arcpy.Parameter(
            displayName="NIR Band Raster",
            name="NIRBandRaster",
            datatype="DERasterDataset",
            parameterType="Required",
            direction="Input"
        )

        #===== Output Parameters for the tool =====

        """The output NDVI raster that is clipped to be within the fire perimeter"""
        param3 = arcpy.Parameter(
            displayName="Raster Within Fire Perimeter, Change year year of raster",
            name="within_fire_perimeter_raster",
            datatype="DERasterDataset",
            parameterType="Required",
            direction="Output"
        )

        """The output NDVI raster that is clipped to be outside of the fire perimeter, 
        this is for comparison purposes and means nothing without the other raster."""
        param4 = arcpy.Parameter(
            displayName="Raster Outside of perimeter, Change year year of raster",
            name="outside_fire_perimeter_raster",
            datatype="DERasterDataset",
            parameterType="Required",
            direction="Output"
        )

        param3.value = "NDVI_year_WithinFirePerimeter" #suggested output name change "year" to the year in question
        param4.value = "NDVI_year_OutsideFirePerimeter"

        params = [param0,param1, param2, param3, param4]
        return params
    

    def execute(self, parameters, messages):
        """This tool calculates NDIV from red and NIR bands, then crops the NDVI raster to the fire perimeter."""
        try:
            start = perf_counter ()

            #==== Calling in Parameters inputs ======
            fire_perimeter = parameters[0].valueAsText
            red_raster = parameters[1].valueAsText
            nir_raster = parameters[2].valueAsText
            within_fire_perimeter_raster = parameters[3].valueAsText
            outside_fire_perimeter_raster = parameters[4].valueAsText

            #Set environment to overwrite outputs and set workspace to the default geodatabase of the current project
            arcpy.env.overwriteOutput = True
            arcpy.env.workspace = arcpy.mp.ArcGISProject("CURRENT").defaultGeodatabase #sends the output to the default geodatabase of the current project
            arcpy.AddMessage('Workspace is set to: ' + arcpy.env.workspace)

            #Ensure that the rasters line up and are in the same coordinate system
            reference_raster(red_raster) #See definition at very top for more detail

            #Step 1: Calculate NDVI : From two seperate raster files, which is achieved using the data download
            arcpy.AddMessage('Calculating NDVI from Red and NIR bands.')
            red = arcpy.Raster(red_raster) #Red band of image, sets up to calculations in future
            nir = arcpy.Raster(nir_raster) #Near-infrared band of image, sets up to calculations in future

            # ndvi = calculate_ndvi(red, nir)
            ndvi = (nir - red) / (nir + red) #normalizes to be within -1 to 1

            arcpy.AddMessage('Extracting Values within and outside fire perimeter')
            WithinFirePerimeter = ExtractByMask(ndvi, fire_perimeter, "INSIDE")   #keeps the NDVI values that are within the fire perimeter
            OutsideFirePerimeter = ExtractByMask(ndvi, fire_perimeter, "OUTSIDE") #keeps the NDVI values that are outside of the fire perimeter

            WithinFirePerimeter.save(within_fire_perimeter_raster)      #Saves raster
            OutsideFirePerimeter.save(outside_fire_perimeter_raster)
            
        except Exception as e:
            arcpy.AddError("An error occurred: {}".format(str(e)))
            arcpy.AddError(traceback.format_exc())
            
        finally:
            end = perf_counter() - start
            arcpy.AddMessage("Execution time: {:.2f} seconds".format(end - start))
        return

class ToolDEM:
    def __init__(self):
        self.label = "DEM Data Proccessing"
        self.description = "Clips DEM and calculates Slope and Raster"
    def getParameterInfo(self):
        """Define the tool parameters."""
        #==== Input parameters for the tool ====

        """This is the same fire perimeter used in other tools"""
        param0 = arcpy.Parameter(
            displayName="Input Fire Perimeter",
            name="input_fire_perimeter",
            datatype="DEFeatureClass",
            parameterType="Required",
            direction="Input"
        )

        """DEM file downloaded from data download script"""
        param1 = arcpy.Parameter(
            displayName="DEM Raster",
            name="DemRaster",
            datatype="DERasterDataset",
            parameterType="Required",
            direction="Input"
        )

        #====== Outputs for Tool =====

        """Creates DEM within and outside fire perimeter"""
        param2 = arcpy.Parameter(
            displayName="DEM Within Fire Perimeter",
            name="dem_within_fire_perimeter_raster",
            datatype="DERasterDataset",
            parameterType="Required",
            direction="Output"
        )

        param3 = arcpy.Parameter(
            displayName="DEM Outside of perimeter",
            name="dem_outside_fire_perimeter_raster",
            datatype="DERasterDataset",
            parameterType="Required",
            direction="Output"
        )

        """Creates Slope Raster within and outside fire perimeter"""
        param4 = arcpy.Parameter(
            displayName = "Slope Raster Within",
            name="Slope Within",
            datatype="DERasterDataset",
            parameterType="Required",
            direction="Output"
        )        
        param5 = arcpy.Parameter(
            displayName = "Slope Raster Outside",
            name="Slope Outside",
            datatype="DERasterDataset",
            parameterType="Required",
            direction="Output"
        )

        """Creates Aspect Raster within and outside fire perimeter"""
        param6 = arcpy.Parameter(
            displayName = "Aspect Raster Within",
            name="Aspect Within",
            datatype="DERasterDataset",
            parameterType="Required",
            direction="Output"
        )
        param7 = arcpy.Parameter(
            displayName = "Aspect Raster Outside",
            name="Aspect Outside",
            datatype="DERasterDataset",
            parameterType="Required",
            direction="Output"
        )
        """Because the environment is set up as the geodatabase, these files will be saved there with these names"""
        param2.value = "DEM_Inside" #Sets up the automatic names for the file
        param3.value = "DEM_Outside"
        param4.value = "Slope_Inside"
        param5.value = "Slope_Outside"
        param6.value = "Aspect_Inside"
        param7.value = "Aspect_Outside"

        params = [param0, param1, param2, param3, param4, param5, param6, param7]
        return params
    def execute(self, parameters, messages):
        """This tool clips a DEM raster to the fire perimeter and saves both the clipped and outside rasters."""
        try:
            start = perf_counter()

            fire_perimeter = parameters[0].valueAsText
            dem_raster = parameters[1].valueAsText
            dem_within = parameters[2].valueAsText
            dem_outside = parameters[3].valueAsText
            slope_inside = parameters[4].valueAsText
            slope_outside = parameters[5].valueAsText
            aspect_inside = parameters[6].valueAsText
            aspect_outside = parameters[7].valueAsText


            arcpy.env.overwriteOutput = True
            arcpy.env.workspace = arcpy.mp.ArcGISProject("CURRENT").defaultGeodatabase #sends the output to the default geodatabase of the current project
            arcpy.AddMessage('Workspace is set to: ' + arcpy.env.workspace)

            reference_raster(dem_raster) #see definition at top for more detail

            arcpy.AddMessage('Extracting DEM by Fire perimeter')
            WithinFirePerimeterDEM = ExtractByMask(dem_raster, fire_perimeter, "INSIDE")
            OutsideFirePerimeterDEM = ExtractByMask(dem_raster, fire_perimeter, "OUTSIDE")

            arcpy.AddMessage('Saving DEM')
            WithinFirePerimeterDEM.save(dem_within)
            OutsideFirePerimeterDEM.save(dem_outside)

            arcpy.AddMessage('Calculating and Saving Slope and Raster')
            arcpy.sa.Slope(WithinFirePerimeterDEM).save(slope_inside) #uses the pre-calculated DEM split to find slope and aspect
            arcpy.sa.Slope(OutsideFirePerimeterDEM).save(slope_outside)
            arcpy.sa.Aspect(WithinFirePerimeterDEM).save(aspect_inside)
            arcpy.sa.Aspect(OutsideFirePerimeterDEM).save(aspect_outside)

        except Exception as e:
            arcpy.AddError("An error occurred: {}".format(str(e)))
            arcpy.AddError(traceback.format_exc())
            
        finally:
            end = perf_counter() - start
            arcpy.AddMessage("Execution time: {:.2f} seconds".format(end - start))
        return
    
class ToolVegDiff:
    def __init__(self):
        self.label = "Vegetation Recovery Analysis"
        self.description = "Creates Difference layers for vegetation recovery analysis."
    def getParameterInfo(self):
        """Input parameters for this tool are all the NDVI's produced by the ToolNDVI"""

        param0 = arcpy.Parameter( #this is the NDVI from before the fire
            displayName="Pre-NDVI",
            name="pre_ndvi",
            datatype="DERasterDataset",
            parameterType="Required",
            direction="Input"
        )

        param1 = arcpy.Parameter( #this is the NDVI from immediately post-fire
            displayName="Post-Immediate NDVI",
            name="post_immediate_ndvi",
            datatype="DERasterDataset",
            parameterType="Required",
            direction="Input"
        )

        param2 = arcpy.Parameter( #this is the NDVI from a few years later
            displayName="Post-Long-Term NDVI",
            name="post_long_term_ndvi",
            datatype="DERasterDataset",
            parameterType="Required",
            direction="Input"
        )

        """ Output Parameters for the tool"""
        param3 = arcpy.Parameter( #This will be immediately post fire - pre fire
            displayName="Burn Difference Layer",
            name="burn_difference_layer",
            datatype="DERasterDataset",
            parameterType="Required",
            direction="Output"
        )

        param4 = arcpy.Parameter( #This will be be few years later - immediatly after
            displayName="Recovery Difference Layer",
            name="recovery_difference_layer",
            datatype="DERasterDataset",
            parameterType="Required",
            direction="Output"
        )

        # Default Values for output Parameters
        param3.value = 'NDVI_Change_Burn'
        param4.value = 'NDVI_Change_Recovery'

        params = [param0, param1, param2, param3, param4]
        return params

    def execute(self, parameters, messages):
        """The source code of the tool."""

        try:

            start = perf_counter()

            #Inputs
            pre_ndvi = arcpy.Raster(parameters[0].valueAsText)
            post_immediate_ndvi = arcpy.Raster(parameters[1].valueAsText)
            post_long_term_ndvi = arcpy.Raster(parameters[2].valueAsText)

            #Outputs
            burn_difference_layer = parameters[3].valueAsText
            recovery_difference_layer = parameters[4].valueAsText

            #Setup Environment
            arcpy.env.overwriteOutput = True
            arcpy.env.workspace = arcpy.mp.ArcGISProject("CURRENT").defaultGeodatabase  
            arcpy.AddMessage('Environment set to: ' + arcpy.env.workspace)

            reference_raster(pre_ndvi) #See definition at top for more information

            arcpy.AddMessage('Starting calculation of burn and recovery differences.')

            """More Recent - Older NDVI Raster Difference"""
            burn_difference = post_immediate_ndvi - pre_ndvi
            recovery_difference = post_long_term_ndvi - post_immediate_ndvi

            burn_difference.save(burn_difference_layer)
            arcpy.AddMessage('Burn difference saved to geodatabase')

            recovery_difference.save(recovery_difference_layer)
            arcpy.AddMessage('Recovery difference saved to geodatabase')

        except Exception as e:
            arcpy.AddError("An error occurred: {}".format(str(e)))
            arcpy.AddError(traceback.format_exc())

        finally:
            end = perf_counter() - start
            arcpy.AddMessage("Execution time: {:.2f} seconds".format(end - start))
        return

class ToolPlots:
    def __init__(self):
        """Define the tool (tool name is the name of the class)."""
        self.label = "Recovery Statistics Tool"
        self.description = "Analyzes NDVI recovery statistics in regards to slope and aspect."

    def getParameterInfo(self):
        """Input Parameters for tool"""
        param0 = arcpy.Parameter( #this can be either the burn or the recovery difference raster
            displayName="NDVI Difference Raster",
            name="NdviRaster",
            datatype="DERasterDataset",
            parameterType="Required",
            direction="Input"
        )

        param1 = arcpy.Parameter( #this can be either slope inside or slope outside
            displayName="Slope_Raster",
            name="Slope_Raster",
            datatype="DERasterDataset",
            parameterType="Required",
            direction="Input"
        )
 
        param2 = arcpy.Parameter( #this can be either aspect inside or aspect outside
            displayName="Aspect_Raster",
            name="Aspect_Raster",
            datatype="DERasterDataset",
            parameterType="Required",
            direction="Input"
        )
        """Output Parameters, Figures and DBF Files"""
        param3 = arcpy.Parameter(
            displayName="RecoverybyAspect",
            name="RecoverybyAspect",
            datatype="DEFile",
            parameterType="Required",
            direction="Output"
        )

        param4 = arcpy.Parameter(
            displayName="RecoverybySlope",
            name="RecoverybySlope",
            datatype="DEFile",
            parameterType="Required",
            direction="Output"
        )

        param5 = arcpy.Parameter(
            displayName= "RecoverybyAspectTable",
            name="RecoverybyAspectTable",
            datatype = "DETable",
            parameterType="Required",
            direction="Output"
        )

        param6 = arcpy.Parameter(
            displayName= "RecoverybySlopeTable",
            name="RecoverybySlopeTable",
            datatype = "DETable",
            parameterType="Required",
            direction="Output"
        )

        param3.value = "ChangebyAspect.png"
        param4.value = "ChangebySlope.png"


        params = [param0, param1, param2, param3, param4, param5, param6]
        return params

    def execute(self, parameters, messages):

        start = perf_counter()

        try:

            arcpy.CheckOutExtension("Spatial")

            ndvi = Raster(parameters[0].valueAsText)
            slope = Raster(parameters[1].valueAsText)
            aspect = Raster(parameters[2].valueAsText)

            recovery_by_aspect = parameters[3].valueAsText
            recovery_by_slope = parameters[4].valueAsText

            recovery_by_aspect_table = parameters[5].valueAsText
            recovery_by_slope_table = parameters[6].valueAsText

            arcpy.env.overwriteOutput = True
            arcpy.env.workspace = arcpy.mp.ArcGISProject("CURRENT").defaultGeodatabase  
            arcpy.AddMessage('Environment set to: ' + arcpy.env.workspace)

            reference_raster(ndvi)

            #======= For the First plot (Mean NDVI per direction)=========

            aspect_zone = Con(((aspect >= 337.5) | (aspect < 22.5)), 1, #North
                Con((aspect >= 22.5) & (aspect < 67.5), 2, #Northeast
                Con((aspect >= 67.5) & (aspect < 112.5), 3, #East
                Con((aspect >= 112.5) & (aspect < 157.5), 4, #Southeast
                Con((aspect >= 157.5) & (aspect < 202.5), 5, #South
                Con((aspect >= 202.5) & (aspect < 247.5), 6, #Southwest
                Con((aspect >= 247.5) & (aspect < 292.5), 7, #West
                Con((aspect >= 292.5) & (aspect < 337.5), 8)))))))) #Northwest

            ZonalStatisticsAsTable( #finds the mean NDVI for each aspect zone, this may be negative, that is fine
                aspect_zone, #category
                "Value",     #Change of NDVI values within raster
                ndvi,        #Change of NDVI Raster
                recovery_by_aspect_table, #Output table for mean NDVI by aspect
                "DATA",
                "MEAN"  
            )

            arcpy.management.AddField(recovery_by_aspect_table, "Direction", "Text", field_length = 15)
            
            Direction_labels = ["N","NE","E","SE","S","SW","W","NW"]            
            aspect_means = [0] * 8

            with arcpy.da.UpdateCursor(    #provide updates to the table
                recovery_by_aspect_table,
                ["Value","Mean","Direction"]
                ) as cursor:
                    for row in cursor:
                        idx = int(row[0])-1 
                        row[2] = Direction_labels[idx] #goes through the labels and plots the in order
                        cursor.updateRow(row)      #this is the change so it is saved to the table
                        aspect_means [idx] = row[1] #adds the means in order         
            
            arcpy.AddMessage("Updated Mean NDVI by aspect Table.")

            angles = np.deg2rad( [0,45,90,135,180,225,270,315]) 

            #======== Start of Aspect Figure Plotting ============
            fig = plt.figure(figsize=(8,8))
            """to make this consistent it would be ideal to add a max and min to the y-value, 
            however it would need to be run once to even find that value.
              I didn't do this but it is done via ax.set_ylim. I've done it in a different context before """
            
            ax = fig.add_subplot(111, projection='polar')
            """The polar projection makes a circular plot, some of the negative values will look weird and that is fine"""

            fig.set_facecolor('#D2D7C3') #set the background color of the outer figure, this matches the poster color

            ax.bar(
                angles,
                aspect_means,
                width=np.deg2rad(40),
                facecolor='#428D27', # color was to match the poster asthetics, it is changeable
                edgecolor='black'
            )

            ax.set_theta_zero_location('N') # plot with north at the top
            ax.set_theta_direction(-1)      # plot with clockwise direction
            """If theta is set to default then the direction this plots will
              start on the right and circle counterclockwise"""
            
            ax.set_xticks(angles)  #Labels the circle by the direction
            ax.set_xticklabels(["N","NE","E","SE","S","SW","W","NW"])
            ax.tick_params(axis='both', which='major', labelsize=20, labelfontfamily='Arial')
            ax.grid(which="major", linewidth=1, color="gray")

            plt.title("Mean NDVI Change by Aspect Direction", fontsize = 28, fontname='Arial')

            plt.savefig(
                recovery_by_aspect,
                dpi=300,
                bbox_inches="tight"
            )

            plt.close()
            arcpy.AddMessage("Mean NDVI by aspect plot saved successfully.")

            #======= Slope Analysis ==========
            slope_zone = Con((slope >= 0) & (slope < 10), 1,
                             Con((slope >= 10) & (slope < 20), 2,
                             Con((slope >= 20) & (slope < 30), 3,
                             Con((slope >= 30) & (slope < 40), 4,
                             Con((slope >= 40) & (slope < 50), 5,
                             Con((slope >= 50) & (slope < 60), 6,
                             Con((slope >= 60) & (slope < 70), 7,
                             Con((slope >= 70) & (slope < 80), 8,
                             Con((slope >= 80) & (slope <= 90), 9,)))))))))


            ZonalStatisticsAsTable(
                slope_zone,
                "Value",
                ndvi,
                recovery_by_slope_table,
                "DATA",
                "MEAN"
            )

            arcpy.management.AddField(recovery_by_slope_table, "Slope_Bin", "Text", field_length = 15)

            slope_labels = ["0-10","10-20","20-30","30-40","40-50","50-60","60-70","70-80","80-90"]
            slope_means = [0] * 9 

            with arcpy.da.UpdateCursor(    #provide updates to the table
                recovery_by_slope_table,
                ["Value","Mean","Slope_Bin"]
                ) as cursor:
                    for row in cursor:
                        idx = int(row[0]) -1 
                        row[2] = slope_labels[idx] #goes through the labels and plots the in order
                        cursor.updateRow(row)      #this is the change so it is saved to the table

                        slope_means [idx] = row[1] #adds the means in order         
            
            fig = plt.figure(figsize=(8,8))
            """The process for this figure is very similar, it just does not need a polar projection"""
            ax = fig.add_subplot(111)

            fig.set_facecolor('#D2D7C3') #set the background color of the outer figure

            ax.bar(
                range(len(slope_labels)),
                slope_means,
                width=0.8,
                facecolor='#428D27',
                edgecolor='black'
            )

            """Again, ax.setylim could be used to keep the scale consistent"""
            ax.set_xticks(range(len(slope_labels)))
            ax.set_xticklabels(slope_labels)
            ax.tick_params(axis='both', which='major', labelsize=16, labelfontfamily='Arial')
            ax.set_ylabel("Mean NDVI", fontname = 'Arial', fontsize = 20)
            ax.set_xlabel("Slope (°)", fontname = 'Arial', fontsize = 20)

            ax.grid(which="major", linewidth=1, color="gray")

            plt.title("Mean NDVI Change by Slope", fontname = 'Arial', fontsize = 28)

            plt.savefig(
                recovery_by_slope,
                dpi=300,
                bbox_inches="tight"
            )

            plt.close()
            arcpy.AddMessage("Mean NDVI by slope plot saved successfully.")

        except Exception as e:
            arcpy.AddError("An error occurred: {}".format(str(e)))
            arcpy.AddError(traceback.format_exc())


        finally:
            arcpy.CheckInExtension("Spatial")
            end = perf_counter() - start
            arcpy.AddMessage("Execution time: {:.2f} seconds".format(end - start))
        