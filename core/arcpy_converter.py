# -*- coding: utf-8 -*-
"""
ArcPy GDB Converter - Run with ArcMap's Python 2.7
Usage: python arcpy_converter.py <input_gdb> <output_gdb>
"""
import sys
import os
import arcpy

def convert_gdb(input_gdb, output_gdb):
    """Convert GDB to FileGDB 9.3 format using ArcPy."""
    try:
        print("Starting ArcPy conversion...")
        print("Input: " + input_gdb)
        print("Output: " + output_gdb)

        # Check if input exists
        if not arcpy.Exists(input_gdb):
            print("ERROR: Input GDB not found: " + input_gdb)
            return False

        # Delete output if exists
        if arcpy.Exists(output_gdb):
            print("Deleting existing output...")
            arcpy.Delete_management(output_gdb)

        # Get output folder and name
        output_folder = os.path.dirname(output_gdb)
        output_name = os.path.basename(output_gdb)

        # Create new FileGDB with 9.3 version
        print("Creating FileGDB 9.3...")
        arcpy.CreateFileGDB_management(output_folder, output_name, "9.3")

        # Copy all feature classes and tables
        arcpy.env.workspace = input_gdb

        # Get all feature datasets
        datasets = arcpy.ListDatasets("*", "Feature")
        if datasets:
            for ds in datasets:
                print("Copying dataset: " + ds)
                arcpy.Copy_management(
                    os.path.join(input_gdb, ds),
                    os.path.join(output_gdb, ds)
                )

        # Get all standalone feature classes
        fcs = arcpy.ListFeatureClasses()
        if fcs:
            for fc in fcs:
                print("Copying feature class: " + fc)
                arcpy.FeatureClassToFeatureClass_conversion(
                    os.path.join(input_gdb, fc),
                    output_gdb,
                    fc
                )

        # Get all tables
        tables = arcpy.ListTables()
        if tables:
            for table in tables:
                print("Copying table: " + table)
                arcpy.TableToTable_conversion(
                    os.path.join(input_gdb, table),
                    output_gdb,
                    table
                )

        print("SUCCESS: GDB converted to 9.3 format")
        return True

    except Exception as e:
        print("ERROR: " + str(e))
        return False

if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python arcpy_converter.py <input_gdb> <output_gdb>")
        sys.exit(1)

    input_gdb = sys.argv[1]
    output_gdb = sys.argv[2]

    success = convert_gdb(input_gdb, output_gdb)
    sys.exit(0 if success else 1)
