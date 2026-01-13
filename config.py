"""
FME Runner Configuration File
=============================
Edit the values below to match your environment.
"""

from fme_runner import Config

config = Config(
    # =========================================================================
    # FME SETTINGS
    # =========================================================================
    # Path to FME executable
    fme_exe_path=r"C:\Program Files\FME\fme.exe",

    # Path to your FME workspace (.fmw file)
    fme_workspace_path=r"C:\Users\ISARJVELADZE\OneDrive\Desktop\Runner\MERIA\FME_PROJ\MERIA.fmw",

    # =========================================================================
    # GDAL SETTINGS
    # =========================================================================
    # ogr2ogr - use "ogr2ogr" if available in PATH (via conda geospatial env)
    # or specify full path like: r"C:\OSGeo4W\bin\ogr2ogr.exe"
    ogr2ogr_path="ogr2ogr",

    # =========================================================================
    # INPUT/OUTPUT PATHS
    # =========================================================================
    # The GDB output by your FME workspace
    fme_output_gdb=r"C:\Users\ISARJVELADZE\OneDrive\Desktop\Runner\MERIA_GDBS\output.gdb",

    # Where to store the converted 9.3 GDBs
    destination_folder=r"C:\Users\ISARJVELADZE\OneDrive\Desktop\Runner\test",

    # =========================================================================
    # RETENTION POLICY
    # =========================================================================
    # Files older than this many days will be deleted from destination_folder
    retention_days=2,

    # =========================================================================
    # LOGGING SETTINGS (Two separate files)
    # =========================================================================
    # Path to log file (all messages: INFO, WARNING, SUCCESS)
    log_file=r"C:\Users\ISARJVELADZE\OneDrive\Desktop\Runner\MERIA\LOGS\fme_runner_log.txt",

    # Path to error file (ERRORS ONLY)
    error_file=r"C:\Users\ISARJVELADZE\OneDrive\Desktop\Runner\MERIA\LOGS\fme_runner_errors.txt",

    # Log level: DEBUG, INFO, WARNING, ERROR
    log_level="INFO",
)
