# module load cdo
import argparse, netCDF4, numpy as np, os, subprocess, sys

import time
start_time = time.time()

"""
Don't need Tmin, Tmax
"""

# Source : ERA5-Land
# resolution : 1801x3600, 0.1-degree, lon 0..359.9, lat 90..-90
# frequency : 1-hourly in monthly files (from first day 01:00 till first day of the next month 00:00)
# variables : t2m [K], sp [Pa], d2m [K], u10 [m/s], v10 [m/s], ssrd [J/m2], strd [J/m2], tp [m], sf [m]

# Target : 3-hourly, 0.125-degree, Europe region

parser = argparse.ArgumentParser(description = "")
parser.add_argument("year", action="store", type=int, help="YEAR")
parser.add_argument("month", action="store", type=int, help="MONTH")
args = parser.parse_args()
years = [args.year]
months = [args.month-1]

path = "/bdd/ERA5-Land/NETCDF/GLOBAL_01/hourly/FC_SF/%(year)s/%(var)s.%(year)s%(month).2d.fs1e5l.GLOBAL_01.nc"
pathout = "/scratchu/lolivera/VERIFY/%(year)s/1H/era5land_v1_%(var)s_1H_%(year)s%(month).2d.nc"
pathgrid = "/scratchu/lolivera/VERIFY"

############################## SELECT THE REGION ##############################

# region = 'Sahel'
region = 'Amazonia'
# region = 'Siberia'

###############################################################################

if region == 'Amazonia':
    north,south,west,east = 0.0, -23.5, -62.0, -43.0
elif region == 'Sahel':
    north,south,west,east = 18.0, 0.0, 10.0, 43.2
elif region == 'Siberia':
    north,south,west,east = 75.6, 51.4, 64.5, 93.4

north = 45.3
south = 45
west = 0
east = 0.3

readvars = [
    dict(name = "Tair",  readname = "t2m", units = "K", longname = "2 metre temperature", cell_methods = "time: instantaneous", interp = "bilinear"),
    # dict(name = "Tmin",  readname = "t2m", units = "K", longname = "2 metre min temperature", cell_methods = "time: min(end)", interp = "bilinear"),
    # dict(name = "Tmax",  readname = "t2m", units = "K", longname = "2 metre max temperature", cell_methods = "time: max(end)", interp = "bilinear"),
    dict(name = "Psurf", readname = "sp", units = "Pa", longname = "Surface pressure", cell_methods = "time: instantaneous", interp = "bilinear"),
    dict(name = "Tdew", readname = "d2m", units = "K", longname = "2 metre dewpoint temperature", cell_methods = "time: instantaneous", interp = "bilinear"),
    dict(name = "Wind_E",  readname = "u10", units = "m/s", longname = "10 metre U wind component", cell_methods = "time: instantaneous", interp = "bilinear"),
    dict(name = "Wind_N",  readname = "v10", units = "m/s", longname = "10 metre V wind component", cell_methods = "time: instantaneous", interp = "bilinear"),

    dict(name = "SWdown", readname = "ssrd", units = "W/m2", longname = "Surface solar radiation downwards", cell_methods = "time: mean(end)", interp = "bilinear"),
    dict(name = "LWdown", readname = "strd", units = "W/m2", longname = "Surface thermal radiation downwards", cell_methods = "time: mean(end)", interp = "bilinear"),
    dict(name = "Precip", readname = "tp", units = "mm/s", coef = 1E-3, longname = "Total precipitation", cell_methods = "time: mean(end)", interp = "nearest"),
    dict(name = "Snowf", readname = "sf", units = "mm/s", coef = 1E-3, longname = "Snowfall", cell_methods = "time: mean(end)", interp = "nearest"),
]
calcvars = [
    dict(name = "RH", units = "%", longname = "Relative humidity", cell_methods = "time: instantaneous", interp = "bilinear"),
    dict(name = "Rainf", units = "mm/s", longname = "Rainfall", cell_methods = "time: mean(end)", interp = "nearest"),
]
postvars = [
    dict(name = "Qair", units = "kg/kg", longname = "Specific humidity", cell_methods = "time: instantaneous", interp = "bilinear"),
]

step = 0.1
lat = np.arange( north, south - 0.01, -step)
lon = np.arange( west, east + 0.01, step)
mf = 1E20
tsunits = "hours since %(year)s-01-01 00:00:00"
calendar = "gregorian"

# calculate saturated water vapor pressure (Pa) at given temperature (degree C)
def calc_pws(t):
    pws = 611.2 * np.exp(17.67 * t / (243.5 + t))
    return pws

# convert dewpoint temperature to relative humidity
# td in C, t in C, p in Pa, RH in %
def TD2RH(td, t, p):
    pw = calc_pws(td)
    pws = calc_pws(t)
    RH = np.clip(pw / pws * 100., 0, 100)
    return RH

# convert relative humidity to specific humidity
# RH in %, t in C, p in Pa, SH in g/g
def RH2SH(RH, t, p):
    pws = calc_pws(t)
    pw = np.clip(RH, 0, 100)/100. * pws
    SH = pw * 0.622 / (p - pw * 0.378)
    return SH

# create and pre-fill output netcdf file
def iniNETCDF(filename, lat, lon, var, tsunits):
    if os.path.exists(filename):
        print("File %s exists... stopping..." % filename)
        sys.exit()
    ncout = netCDF4.Dataset(filename, "w")
    ncout.createDimension("lon", len(lon))
    ncout.createDimension("lat", len(lat))
    ncout.createDimension("time", None)

    ncout.createVariable("lon", "f4", ("lon",))
    ncout.createVariable("lat", "f4", ("lat",))
    ncout.createVariable("time", "f8", ("time",))
    ncout.createVariable(var["name"], "f4", ("time", "lat", "lon"), fill_value = mf)

    ncout.variables["lon"].setncatts(dict(standard_name = "longitude", units = "degrees_east", long_name = "longitude", axis = "X"))
    ncout.variables["lat"].setncatts(dict(standard_name = "latitude", units = "degrees_north", long_name = "latitude", axis = "Y"))
    ncout.variables["time"].setncatts(dict(standard_name = "time", units = tsunits, long_name = "time", calendar = calendar, axis = "T"))
    ncout.variables[var["name"]].setncatts(dict(missing_value = mf, units = var["units"], long_name = var["longname"], cell_methods = var["cell_methods"]))

    ncout.variables["lon"][:] = lon
    ncout.variables["lat"][:] = lat
    return ncout

for year in years:
    yearpath = os.path.split(pathout)[0] % dict(year=year)
    if not os.path.exists(yearpath): os.makedirs(yearpath)
    os.chdir(yearpath)
    # subprocess.call("cp %s/grid*.txt ." % pathgrid, shell=True)
    for month in months:
        if os.path.exists(pathout % dict(year=year, month=month+1, var="Tair")): continue

        # read available variables and extract to VERIFY region
        for var in readvars:
            print(year, month, var["name"])

            nc = netCDF4.Dataset(path % dict(var=var["readname"], year=year, month=month+1))
            nclon = nc.variables["longitude"][:]
            nclon = np.where(nclon > 180, nclon-360, nclon)
            nclat = nc.variables["latitude"][:]
            ilon = np.where((nclon >= west) & (nclon <= east))[0]
            ilat = np.where((nclat >= south) & (nclat <= north))[0]
            lonroll = (nclon[ilon]<0).sum()
            ts = netCDF4.num2date(nc.variables["time"][:], units = nc.variables["time"].getncattr("units"), calendar = nc.variables["time"].getncattr("calendar"))

            ncout = iniNETCDF(filename="temp_%s.nc" % var["name"], lat=lat, lon=lon, var=var, tsunits=tsunits % dict(year=year))
            # ncout.variables["time"][:] = netCDF4.date2num(ts[2::3], units = tsunits % dict(year=year), calendar = calendar)
            ncout.variables["time"][:] = netCDF4.date2num(ts, units = tsunits % dict(year=year), calendar = calendar)

            """
            not need of idx for instantaneous Variables, JUST read all variable and extract for the region.
            """
############
            if "instantaneous" in var["cell_methods"]:
                vardata = nc.variables[var["readname"]][:,ilat,:][:,:,ilon]
            else:
                # vardata = nc.variables[var["readname"]][:,ilat,:][:,:,ilon]
                # # Keep first step, and the rest take the difference: a[i+1] - a[i]
                # vardata = np.ma.append(vardata[0:1,:,:], np.diff(vardata, axis=0), axis=0) / (60*60)
                if ts[idx].hour == 0:
                    vardata = nc.variables[var["readname"]][:,ilat,:][:,:,ilon] / (60*60)
                else:
                    vardata = (nc.variables[var["readname"]][(idx+1)] - nc.variables[var["readname"]][idx]) / (60*60)

            # vardata = np.roll(vardata[ilat,:][:,ilon], lonroll, axis=1)
            if "coef" in var: vardata = vardata * var["coef"]
            ncout.variables[var["name"]][:] = vardata
            ncout.close()
            nc.close()
            
        #     for idx in range(int(len(ts))):
        #         print(ts[idx], ts[idx].hour == 0)
        #         if "instantaneous" in var["cell_methods"]:
        #             data = nc.variables[var["readname"]][idx]
        # #         elif var["name"] == "Tmin":
        # #             data = nc.variables[var["readname"]][idx*3 : (idx+1)*3].min(axis=0)
        # #         elif var["name"] == "Tmax":
        # #             data = nc.variables[var["readname"]][idx*3 : (idx+1)*3].max(axis=0)
        #         else:
        #             if ts[idx].hour == 0:
        #                 data = nc.variables[var["readname"]][idx] / (60*60)
        #             else:
        #                 data = (nc.variables[var["readname"]][(idx+1)] - nc.variables[var["readname"]][idx]) / (60*60)
        #         data = np.roll(data[ilat,:][:,ilon], lonroll, axis=1)
        #         if "coef" in var: data = data * var["coef"]
        #         ncout.variables[var["name"]][idx] = data
        #     ncout.close()
        #     nc.close()
############


        # calculate other variables
        for var in calcvars:
            print(year, month, var["name"])

            ncout = iniNETCDF(filename="temp_%s.nc" % var["name"], lat=lat, lon=lon, var=var, tsunits=tsunits % dict(year=year))
            # ncout.variables["time"][:] = netCDF4.date2num(ts[2::3], units = tsunits % dict(year=year), calendar = calendar)
            ncout.variables["time"][:] = netCDF4.date2num(ts, units = tsunits % dict(year=year), calendar = calendar)

            if var["name"] == "RH":
                read = dict()
                for invar in ["Tair", "Psurf", "Tdew"]:
                    nc = netCDF4.Dataset("temp_%s.nc" % invar)
                    read[invar] = nc.variables[invar][:]
                    nc.close()
                vardata = TD2RH(read["Tdew"]-273.15, read["Tair"]-273.15, read["Psurf"])
            elif var["name"] == "Rainf":
                read = dict()
                for invar in ["Precip", "Snowf"]:
                    nc = netCDF4.Dataset("temp_%s.nc" % invar)
                    read[invar] = nc.variables[invar][:]
                    nc.close()
                vardata = read["Precip"] - read["Snowf"]

            ncout.variables[var["name"]][:] = vardata
            ncout.close()

        # # regrid to VERIFY resolution
        # for var in readvars + calcvars:
        #     if var["name"] == "Tdew": continue

        #     # subprocess.call("cdo --history remapnn,grid0125.txt -setgrid,grid01.txt temp_%(var)s.nc temp_%(var)s_nn.nc" % dict(var=var["name"]), shell=True)
        #     subprocess.call("cdo fillmiss temp_%(var)s.nc temp_%(var)s_nn.nc" % dict(var=var["name"]), shell=True)

        #     if var["interp"] == "bilinear":
        #         # subprocess.call("cdo --history remapbil,grid0125.txt -setgrid,grid01.txt temp_%(var)s.nc temp_%(var)s_bi.nc" % dict(var=var["name"]), shell=True)
        #         subprocess.call("cdo griddes temp_%(var)s.nc > gridfile.txt" % dict(var=var["name"]), shell=True)
        #         subprocess.call("cdo --history remapbil,gridfile.txt temp_%(var)s.nc temp_%(var)s_bi.nc" % dict(var=var["name"]), shell=True)
        #         ncbi = netCDF4.Dataset("temp_%s_bi.nc" % var["name"])
        #         ncnn = netCDF4.Dataset("temp_%s_nn.nc" % var["name"], "r+")
        #         varbi = ncbi.variables[var["name"]][:]
        #         varnn = ncnn.variables[var["name"]][:]
        #         merge = np.ma.where((varbi.mask==True) & (varnn.mask== False), varnn, varbi) 
        #         ncnn.variables[var["name"]][:] = merge
        #         ncbi.close()
        #         ncnn.close()

        #     subprocess.call("mv temp_%s_nn.nc %s" % (var["name"], os.path.split(pathout)[-1] % dict(year=year, month=month+1, var=var["name"])), shell=True)
        
        # ONLY change filenames - NOT regrid
        for var in readvars + calcvars:
            if var["name"] == "Tdew": continue
            subprocess.call("mv temp_%s.nc %s" % (var["name"], os.path.split(pathout)[-1] % dict(year=year, month=month+1, var=var["name"])), shell=True)

        # calculate specific humidity
        var = postvars[0]
        print(var["name"], month)
        read = dict()
        for invar in ["RH", "Tair", "Psurf"]:
            nc = netCDF4.Dataset(os.path.split(pathout)[-1] % dict(year=year, month=month+1, var=invar))
            read[invar] = nc.variables[invar][:]
            if invar == "Tair":
                for item in ["lat", "lon", "time"]:
                    read[item] = nc.variables[item][:]
            nc.close()
        vardata = RH2SH(read["RH"], read["Tair"]-273.15, read["Psurf"])

        ncout = iniNETCDF(filename=os.path.split(pathout)[-1] % dict(year=year, month=month+1, var=var["name"]), lat=read["lat"], lon=read["lon"], var=var, tsunits=tsunits % dict(year=year))
        ncout.variables["time"][:] = read["time"]
        ncout.variables[var["name"]][:] = vardata
        ncout.close()

        # NOT needed because temp*.nc --> pathout in step before (instead of regridding)
        # # delete temporary files
        # subprocess.call("rm -f temp*.nc", shell=True)


print("--- Processing time in the box lat: [%s-%s], lon:[%s-%s]: %.2f minutes ---" % (north, south, west, east, (time.time()  - start_time) / 60))