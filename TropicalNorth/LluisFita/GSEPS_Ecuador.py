# PyNCplot
# Python to manage netCDF files.
# L. Fita, Centro de Investigaciones del Mar y la Atmosfera (CIMA), Argentina
# From L. Fita work in different places: CCRC (Australia), LMD (France)
# More information at: http://www.xn--llusfb-5va.cat/python/PyNCplot
#
# pyNCplot and its component nc_var.py comes with ABSOLUTELY NO WARRANTY. 
# This work is licendes under a Creative Commons 
#   Attribution-ShareAlike 4.0 International License (http://creativecommons.org/licenses/by-sa/4.0)
#
## Python script to indepdententy test different components 
## L. Fita, CIMA. 
####### ####### ##### ##### #### ### ## #

from optparse import OptionParser
import numpy as np
from netCDF4 import Dataset as NetCDFFile
import os
import re
import subprocess as sub
import numpy.ma as ma
import matplotlib as mpl
mpl.use('Agg')
from matplotlib.pylab import *
import matplotlib.pyplot as plt
import cartopy.crs as ccrs
from cartopy.mpl.geoaxes import GeoAxes
import cartopy.feature as cfeature
from cartopy.mpl.ticker import LongitudeFormatter, LatitudeFormatter
from cartopy.io.img_tiles import GoogleTiles

from mpl_toolkits.mplot3d import Axes3D
import pickle
import datetime as dt

# Importing generic tools file 'generic_tools.py' and the others
import generic_tools as gen
import nc_var_tools as ncvar
import drawing_tools as drw
import diag_tools as diag
import diagvar_tools as diagvar 
import geometry_tools as geo
import physics_tools as phys

# Importing Fortran modules and the others
import module_ForDef as fdef
import module_ForDiag as fdiag
import module_ForGen as fgen
import module_ForSci as fsci

fscratch = False
gscratch = True

mainn = 'GSEPS_Ecuador'

# Copernius forum: https://forum.ecmwf.int/t/seasonal-forecast-data-soillayer-values-for-each-model/13242/2

# https://confluence.ecmwf.int/display/CKB/C3S+Seasonal+Forecasts
# https://confluence.ecmwf.int/display/CKB/Description+of+System9-v20250101+C3S+contribution#:~:text=Soil%20levels%20(layers)

# /datos/MOD/Copernicus/GSEPS/*/practot/2024/*
infold = '/datos/MOD/Copernicus'

Name = 'TNA'

# Dictionary of domains of analysis
#   [domainName]: {'nameS': [DomainNameInFigure], varn1: [min,max,maxindiv], ..., varnM:[min,max,maxindiv],
#     'lonlatbox': [CENTlon,CENTlat,dlon,dlat], 'variables': [varn1, ..., varnM]}
#     Slow varying conditions
#    SSTs over the Atlantic: SST-TNA 60°W-20°W, ~ 5°N - 25°N
#    Soil moisture: PENDING
#    Land-Sea Contrast - subtract near surface temperature (TAS) over two regions:
#    TAS over the Atlantic: 60°W–30°W, 5°N–25°N
#    TAS over land : 80°W - 60°W, 10°S - 0°N
#   3. Trade Winds and water vapor transport towards continent:
#      Trade winds: 850hPa zonal wind 10°N-20°N, 70°W-40°W 
#       Specific humidity times wind vector qV@850hPa : 70°W - 40°W , 0°N - 20°N 
#      Cross-equatorial flow: 925 hPa meridional wind 75°W–65°W, 5°S–5°N
#     Región en Ecuador y el piedemonte: [4°S-1°N, 78.5°W-73.5°W]
#    Región misma latitud en Amazonas: [4°S-1°N, 61.5°W-56.5°W]


Namelimits = {
  'Ecuador': {'nameS': 'Ecuador', 'tp': [0., 25000., 30000.], 'vsw': [0.05, 0.45, 0.5],             \
    'lonlatbox': [-78.534035, -1.273542, 3.,3.], 'variables': ['tp', 'vsw']},                       \
  'ECdams': {'nameS': 'Ecuador dams', 'tp': [0., 5000., 5000.], 'vsw': [0.01, 0.45, 0.5],           \
    'lonlatbox': [-78.8, -2.7, 1.5, 1.5], 'variables': ['tp', 'vsw']},                                \
  'CaribeanSea': {'nameS': 'Caribean Sea', 'sst': [298.,305.,305.], 'lonlatbox': [-70.,15.,10.,5.], \
    'variables': ['sst']},                                                                          \
  'TNA': {'nameS': 'TNA', 'sst': [295.,305.,305.], 'lonlatbox': [-40., 15., 20., 10.],              \
    'variables': ['sst']},                                                                          \
  'LANDSEActst_Atl': {'nameS': 'Land-Sea contrast Atlantic', 'tsk': [298., 305., 305.],             \
    'sst': [298.,305.,305.], 'lonlatbox': [-75., 15., 15., 10.], 'variables': ['tsk', 'sst']},      \
  'LANDSEActst_land': {'nameS': 'Land-Sea contrast land', 'tsk': [298., 305., 305.],                \
    'lonlatbox': [-70., -5., 15., 5.], 'variables': ['tsk']},                                       \
  'TradeWinds': {'nameS': 'Trade winds', 'ua': [-40., 40., 40.], 'va': [-40., 40., 40.],            \
    'lonlatbox': [-55., 15., 15., 5.], 'variables': ['ua', 'va']},                                  \
  'VIM': {'nameS': 'Moisture transport', 'ua': [-40., 40., 40.], 'va': [-40., 40., 40.],            \
    'qv': [0.0, 0.02, 0.02], 'lonlatbox': [-55., 10., 15., 10.], 'variables': ['ua','va','qv']},    \
  'EQflow': {'nameS': 'Cross Equatorial flow', 'va': [-40.,40.,40.], 'lonlatbox': [-70.,0.,5.,5.],  \
    'variables': ['va']},                                                                           \
  'latECAndes': {'nameS': 'latitudinal Ecuador-Andes', 'tp': [0.,500.,5000.], 'ua': [-40.,40.,40.], \
    'va': [-40.,40.,40.], 't2m': [280.,310.,310.], 'vsw': [0.05,0.45,0.5],                          \
    'lonlatbox': [-76., -1.5, 2.5, 2.5], 'variables': ['tp', 'ua', 'va', 't2m','vsw']},             \
  'latECAmz': {'nameS': 'latitudinal Ecuador-Amazon', 'tp': [0.,500.,5000.], 'ua': [-40.,40.,40.],  \
    'va': [-40.,40.,40.], 't2m': [280.,310.,310.], 'vsw': [0.05,0.45,0.5],                          \
    'lonlatbox': [-59., -1.5, 2.5, 2.5], 'variables': ['tp', 'ua', 'va', 't2m','vsw']}
}

# Indices to use
lindices = ['TNA', 'LANDSEActst', 'TradeWinds', 'MoistTransp', 'EQflow', 'latEC']
indices = {'TNA': ['Tropical North Atlantic', ['TNA']], \
  'LANDSEActst': ['Land-Sea contrast', ['LANDSEActst_Atl', 'LANDSEActst_land']],  \
  'TradeWinds': ['Trade Winds', ['TradeWinds']], \
  'MoistTransp': ['Moist transport', ['VIM']], \
  'EQflow': ['Cross Equatorial flow', ['EQflow']], \
  'latEC': ['latitudinal flow Ecuador-Amazon', ['latECAndes', 'latECAmz']]
}

namedicv = Namelimits[Name]

# Variables to process
varns = namedicv['variables']
#varns = ['practot', 'swvl']
#varns = ['sst']

# Dictionary for the variables
#   [filevarn]: [CFvarn, unitsref, stats, reflay, reflev]
##  namedicv['tp'][0], namedicv['tp'][1], namedicv['tp'][2]
CFvarns = {
  'practot': ['tp', 'mm', 'sum', None, None],      \
  'swvl': ['vsw', 'm**3m**-3', 'mean', [[0.0,0.07], [0.07,0.28], [0.28,1.], [1.,2.89]], None], \
  'sst': ['sst', 'K', 'mean', None, None], \
  'tsk': ['tsk', 'K', 'mean', None, None], \
  'ua': ['ua', 'ms-1', 'mean', None, [925.,850.]], \
  'va': ['va', 'ms-1', 'mean', None, [925.,850.]], \
  'vim': ['vim', 'kgkg-1ms-1', 'mean', None, [850.]], \
}

yearS = '2024'

reftimeu = 'days since 1949-12-01 00:00:00'

# GCM dictionary
#    [gcmn] = [GCMlabel, color, linetype, [soilLayerbnds]]
gcmdictionary = {
  'BOM': ['BoM', '#EE7F00', '-', [[0.,0.1], [0.1,0.35], [0.35,1.], [1.,3.]]],  \
  'CMCC': ['CMCC', '#00EE00', '-', [[0.,0.0175], [0.0175,0.0451], [0.0451,0.0906], [0.0906,0.1655], \
    [0.1655,0.2891], [0.2891,0.4929], [0.4929,0.8289], [0.8289,1.3828], [1.3828,2.2961], \
    [2.2961,3.8019]]], \
  'DWD': ['DWD', '#7F7F7F', '-', [[0.,0.065], [0.065,0.319], [0.319,1.232], [1.232,4.134], [4.134,9.834]]], \
  'ECCC': ['ECCC', '#EEEE00', '-', [[0.,0.10], [0.1,2.8]]], \
  'ECMWF': ['ECMWF', '#EE00E7', '-', [[0.0,0.07], [0.07,0.28], [0.28,1.], [1.,2.89]]], \
  'MeteoFrance': ["Météo France", '#0000EE', '-', [[0.,0.01], [0.01,0.04], [0.04,0.1], [0.1,0.2], \
    [0.2,0.4], [0.4,0.6], [0.6,0.8], [0.8,1.0], [1.0,1.5], [1.5,2.0], [2.0,3.0], [3.0,5.0], \
    [5.0,8.0], [8.0,12.0]]], \
  'JMA': ['JMA', '#EE0000', '-', [[0.,0.02], [0.02,0.07], [0.07,0.19], [0.19,0.49], [0.49,0.99], [0.99,1.99], \
    [1.99,3.49]]], \
  'NCEP': ['NCEP', '#7F007F', '-', [[0.,0.1], [0.1,0.4], [0.4,1.], [1.,2.]]], \
  'UKMetOffice': ['UK Met Office', '#7F7F00', '-', [[0.,0.1], [0.1,0.35], [0.35,1.0], [1.0,3.0]]]
}

# In observations
infoldobs = '/datos/OBS/SFCstations/ANDEX/AndAMOS/TropicalNorth'

# In geogrid
#infoldgeo = '/datos/MOD/EXPS/AndAMOS/Experiencies/TropicalNorth/geogrid'
infoldgeo = '/datos/MOD/EXPS/Foehn_Ecuador/geogrid/dom3_3'

# time values
tkind = 'exct,2,m'
tfmt = '%b'
tlabel = 'month'
tykind = 'exct,1,y'
tyfmt = '%Y'

kfig = 'png'
scl = 1.6
figsizev = (8*scl,5*scl)
Ndpi = 300

Mfoldmean = 'hindcast_climate_mean_monthly_mean/1981-2024/'
gcm = 'ECMWF'
Hfilenmean = 'GSEPS_SA_sfcECMWF_1981-2024'
Mfilenmean = '01-06mon'
Tfilenmean = '.nc'


####### ###### ##### #### ### ## #
def values_file(fn):
    """ Retrieving information from the name of the file
      fn: name of the file
    """
    fname = 'values_file'
    
    secs = fn.split('/')
    Nsecs = len(secs)
    filen = secs[Nsecs-1]
    fcst = secs[Nsecs-2]
        
    gcmS = filen.split('_')[2]
    Lgcm = len(gcmS)
        
    # Only surface variables 'sfc[GCM]'
    gcm = gcmS[3:Lgcm]
    print (filen, gcm, fcst)

    return filen, fcst, gcmS, gcm

def get_time(onc, timen):
    """ Function to get time values
      onc: NetCDF object file
      timen: name of the time variable
    """
    fname = 'get_time'

    otime = onc.variables[timen]
    timeu = otime.units

    Nfcstreftimes = len(onc.dimensions['forecast_reference_time'])
    if Nfcstreftimes > 1:
        print ('    more than 1 forecast_reference_time !', Nfcstreftimes)
        print ('    getting the smallest one')
        ovareft = onc.variables['forecast_reference_time']
        varreft = ovareft[:]
        varreftn = varreft.min()
        lvarreft = list(varreft)
        ireft = lvarreft.index(varreftn)
        time = otime[ireft,:]
    else:
        ireft = 0 
        time = otime[:]
          
    dimt = time.shape[0]

    return time, timeu, dimt, ireft

def time_seconds(time, timeu):
    """ Function to provide delta-time from a series of CFtimes
      time: time values
      timeu: CF time units
    """
    fname = 'time_seconds'
    
    ddt = timeref[1]-timeref[0]
    uut = timeu.split(' ')[0]
    if uut == 'days':
        dtsec = 24*60.*60.
    elif uut == 'hours':
        dtsec = 60.*60.
    elif uut == 'minutes':
        dtsec = 60.
    elif uut == 'seconds':
        dtsec = 1.
    ddt = ddt*dtsec

    return ddt, dtsec

def ijlonlatbox(onc, lonn, latn, lonlatbox, dbg=False):
    """ Function to retrieve the grid point coordinates of a lonlatbox
      onc: NetCDF object
      lonn: name of the longitudes
      latn: name of the latitudes
      lonlatbox: coordinates of the lon/lat box [SWlon, SWlat, NElon, NElat]
    """
    fname = 'ijlonlatbox'
    
    olon = onc.variables[lonn]
    olat = onc.variables[latn]

    lon1D = olon[:]
    lat1D = olat[:]

    lon,lat = np.meshgrid(lon1D,lat1D)

    [iSW, jSW], distSW = gen.mindist(lon,lat,lonlatbox[0],lonlatbox[1])
    [iNE, jNE], distNE = gen.mindist(lon,lat,lonlatbox[2],lonlatbox[3])

    if jSW > jNE:
        jSWb = jSW + 0
        jSW = jNE + 0
        jNE = jSWb + 0

    if dbg:
        print ('    ' + fname + ' _______')
        print ('      ij SW:', iSW, jSW)
        print ('      ij NE:', iNE, jNE)

    return iSW, jSW, distSW, iNE, jNE, distNE

def get_variable(onc, vn, CFvn, ijlonlatb, ireft, data, gcm, maxNlevs, dbg=False):
    """Function to get a variable within a lonlatbox
      onc: netCDF object
      vn: name of the variable
      CFvn: CF-name of the variable
      ijlonlatb: ij coordinates of the vertices of a lon/lat box [iSW,jSW,iNE,jNE]
      ireft: reference time-step
      data: dictionbary where all the data is kept
      gcm: model name
      maxNlevs: maximum amount of levels
    """
    fname = 'get_variable'
    
    iSW = ijlonlatb[0]
    jSW = ijlonlatb[1]
    iNE = ijlonlatb[2]
    jNE = ijlonlatb[3]
    
    ovar = onc.variables[vn]
    rank = len(ovar.shape)
    varu = ovar.units

    if dbg:
        print ('    ' + fname)
        print ('      vn', vn, 'shape:', ovar.shape, 'rank', rank)

    if rank == 5 or rank == 6:                   
        if CFvn == 'vsw':
            # Getting all layers
            varv = ovar[:,ireft,:,:,jSW:jNE+1,iSW:iNE+1]
            spcdims = (3,4)
            if gcm + '_Nlevs' not in data:
                data[gcm + '_Nlevs'] = varv.shape[2]
                if varv.shape[2] > maxNlevs: maxNlevs = varv.shape[2]
        else:
            varv = ovar[:,ireft,:,jSW:jNE+1,iSW:iNE+1]                        
            spcdims = (2,3)
    else:
        ldims = list(ovar.dimensions)
        if gen.searchInlist(ldims, 'number'):
            print ('  ' + fname)
            print (ovar.dimensions)
            print ('  I do not know how to proceed to get ensemble values')
            raise Exception('  wrong rangk', rank)
        else:
            print ('  ' + fname + ': No ensemble !!')
            dimt = ovar.shape[1]
            dimy = jNE-jSW+1
            dimx = iNE-iSW+1
            if CFvn == 'vsw':
                # Getting all layers
                dimz = ovar.shape[2]
                varv = np.full((1,dimt,dimz,dimy,dimx), 0.)
                varv[0,:,:,:] = ovar[0,:,:,jSW:jNE+1,iSW:iNE+1]
                spcdims = (3,4)
            else:
                varv = np.full((1,dimt,dimy,dimx), 0.)
                varv[0,:,:,:] = ovar[0,:,jSW:jNE+1,iSW:iNE+1]
                varv[0,:,:,:] = ovar[0,:,jSW:jNE+1,iSW:iNE+1]                        
                spcdims = (2,3)

    return varv, varu, rank, dimx, dimy, dimz, dimt, spcdims, maxNlevs

def get_zvar(onc, zvarn, gzvar, dbg=False):
    """Function to get z-variable
      onc: netCDF object
      zvarn: name of the z-variable
      gzvar: expected characteristics of the variable
    """
    fname = 'get_zvar'
    
    ovar = onc.variables[zvarn]
    Ngzvar = len(gzvar)
    if ovar.shape[0] != Ngzvar:
        raise Exception("Different amount of '" + zvarn + "' from data", ovar.shape[0], \
          'Copernicus reference', Ngzvar)
    if ovar[1] != 2:
        if len(ovar.shape) == 1:
            zvar = ovar[:]
            dimz = ovar.shape[0]
            zvarbnd = np.full((dimz,2), 0.)
            zvarbnd[1:dimz,0] = (zvar[1:dimz] + zvar[0:dimz-1])/2.
            zvarbnd[0:dimz-1,1] = (zvar[1:dimz] + zvar[0:dimz-1])/2.
        else:
            zvarbnd = ovar[:]
            dimz = ovar.shape[0]
            zvar = np.full((dimz), 0.)
            for iz in range(dimz):
                zvar[iz] = (zvarbnd[iz,0] + zvarbnd[iz,1])/2.

    else:
        zvarbnd = np.asarray(gzvar)
        dimz = Ngzvar + 0
        zvar = np.full((dimz), 0.)
        for iz in range(dimz):
            zvar[iz] = (zvarbnd[iz,0] + zvarbnd[iz,1])/2.

    return zvar, dimz, zvarbnd 

#######    #######
## MAIN
    #######
obsfoldfiles = gen.files_folder_HMT(folder=infoldobs, head='',middle='',    \
  tail='.nc', rmfolder=False)
    
NameS = namedicv['nameS']
lonlat = namedicv['lonlatbox']

Eccent = [lonlat[0], lonlat[1]]
dlon = lonlat[2]
dlat = lonlat[3]
lonlatbox = [Eccent[0]-dlon, Eccent[1]-dlat, Eccent[0]+dlon, Eccent[1]+dlat]

for vn in varns:
    data = {}
    
    maxNlevs = -1
    
    CFdicv0 = CFvarns[vn]
    CFdicv = CFdicv0[0:2] + [namedicv[vn][0], namedicv[vn][1], namedicv[vn][2]] + [CFdicv0[2]]
    CFvn = CFdicv[0]
    
    # Anomalies
    filen0 = infold + gcm + '/' + vn + '/' + Mfoldmean + '/' + fcst + '/' + Hfilenmean + '_' + vn + '_' + \
      Mfilenmean + '_ensMEAN' + Tfilenmean
    ifile = 0
    objn = 'pkls/GSEPS_' + yearS + "_" + Name + "_anom_" + CFvn + ".pkl"
    if fscratch: sub.call('rm ' + objn, shell=True)
        
    if os.path.isfile(objn):
        print ("  reading '" + objn + "' ...")
        with open(objn, 'rb') as inp:
            data = pickle.load(inp)
    else:
        print ("  writing '" + objn + "' ...")
        vnS = '/' + vn + '/' + Mfolmean + '/*/' + Hfilemean
        meanfoldfiles = gen.files_folder_HMT(folder=infold, head='GSEPS/',middle=vnS,    \
          tail='.nc', rmfolder=False)
        for fn in meanfoldfiles:
            secs = fn.split('/')
            Nsecs = len(secs)
            filen = secs[Nsecs-1]
            fcst = secs[Nsecs-2]
        
            gcmS = filen.split('_')[2]
            Lgcm = len(gcmS)
        
            # Only surface variables 'sfc[GCM]'
            gcm = gcmS[3:Lgcm]
            print (filen, gcm, fcst)
            gcmdicv = gcmdictionary[gcm]
        
            indat = gcm + '_' + fcst 
        
            try:
                onc = NetCDFFile(fn, 'r')
            except:
                print ("  '" + fn + "' not ready....")
                continue

    
    # Ensemble memebers
    ifile = 0
    objn = 'pkls/GSEPS_' + yearS + "_" + Name + "_" + CFvn + ".pkl"
    if fscratch: sub.call('rm ' + objn, shell=True)
        
    if os.path.isfile(objn):
        print ("  reading '" + objn + "' ...")
        with open(objn, 'rb') as inp:
            data = pickle.load(inp)
    else:
        print ("  writing '" + objn + "' ...")
        vnS = '/' + vn + '/' + yearS + '/*/'
        foldfiles = gen.files_folder_HMT(folder=infold, head='GSEPS/',middle=vnS,    \
          tail='.nc', rmfolder=False)
        for fn in foldfiles:
            filen, fcst, gcmS, gcm = values_file(fn)
                        
            gcmdicv = gcmdictionary[gcm]
        
            indat = gcm + '_' + fcst 
        
            try:
                onc = NetCDFFile(fn, 'r')
            except:
                print ("  '" + fn + "' not ready....")
                continue
        
            if indat + '_time' not in data:
                time, timeu, dimt, ireft = get_time(onc, timen)

                timeref = gen.coincident_CFtimes(time, reftimeu, timeu)
                data[indat+'_time'] = timeref
                data[indat+'_timeu'] = reftimeu

                ddt, dtsec = time_seconds(time, timeu)
                
                # Month intervals
                monint = gen.get_time_intervals([timeref], reftimeu, 'centered', '1|m', \
                  timeref[0], timeref[dimt-1], 'con')
                data[indat+'_monint'] = monint
                data[indat+'_timemon'] = monint['time_centered']
                data[indat+'_timebndsmon'] = monint['time_bounds']

            # Ecuador lon,lat box
            if gcm + '_lonlatbox' not in data:

                iSW, jSW, distSW, iNE, jNE, distNE = ijlonlatbox(onc, lonn, latn, lonlatbox)
                
                data[gcm + '_lonlatbox_ijSW' ] = [iSW, jSW]
                data[gcm + '_lonlatbox_ijNE' ] = [iNE, jNE]            
                data[gcm + '_lonlatbox_lon' ] = lon[jSW:jNE+1,iSW:iNE+1]
                data[gcm + '_lonlatbox_lat' ] = lat[jSW:jNE+1,iSW:iNE+1]
        
            else:
                [iSW, jSW] = data[gcm + '_lonlatbox_ijSW' ] 
                [iNE, jNE] = data[gcm + '_lonlatbox_ijNE' ]

            ijlonlatb = [iSW, jSW, iNE, jNE]
        
            if indat not in data:

                varv, varu, rank, dimx, dimy, dfimz, dimt, spcdims, maxNlevs = get_variable(onc, CFvn, \
                  CFdicv[0], ijlonlatb, ireft, data, gcm, maxNlevs)
                            
                if CFdicv[0] == 'tp':
                    dvarv = varv*0.
                    dvarv[:,1:dimt,...] = varv[:,1:dimt,...] - varv[:,0:dimt-1,...]
                    act, varv = gen.equal_units(gen.units_lunits(CFdicv[1]), varu, \
                      dvarv, ddt)

                elif CFdicv[0] == 'va':
                    zvarn = 'pressure_level'
                    dimt = varv.shape[1]
                    act, varv = gen.equal_units(gen.units_lunits(CFdicv[1]), varu, \
                      varv, ddt)
                    if gcm + zvarn not in data:
                        gzvar = gcmdicv[3]
                        zvar, dimz, zvarbnd = get_zvar(ovar, zvarn, gzvar)
                                
                        data[gcm + '_' + zvarn + 'Nlevs'] = dimz
                        data[gcm + '_' + zvarn] = zvar
                        data[gcm + '_' + zvarn + 'bnds'] = zvarbnd                        
                        
                        refdimz = dimz + 0
                        if 'ref_' + zvarn + 'Nlevs' not in data:
                            refzvarbnds = np.asarray(CFdicv0[2])
                            refdimz = refzvarbnds.shape[0]
                            refzvar = np.full((refdimz), 0.)
                            for iz in range(refdimz):
                                refzvar[iz] = 0.5*(refzvarbnds[iz,0]+refzvarbnds[iz,1])
                            data['ref_' + zvarn + 'Nlevs'] = refdimz
                            data['ref_' + zvarn] = refzvar
                            data['ref_' + zvarn + 'bnds'] = refzvarbnds

                        gNlevs = data[gcm + '_' + zvarn + 'Nlevs']
                        gzvar = data[gcm + '_' + zvarn]
                        gzvarbnds = data[gcm + '_' + zvarn + 'bnds']
                        refdimz = data['ref_' + zvarn + 'Nlevs']
                        refzvar = data['ref_' + zvarn]
                        refzvarbnds = data['ref_' + zvarn + 'bnds']

                        intrefz, weights = gen.interpolate_layers(gzvarbnds, refzvarbnds, dbg=True)
                        data[gcm + '_int' + zvarn + '_i'] = intrefz
                        data[gcm + '_int' + zvarn + '_wgts'] = weights
                        #raise Exception('test ' + zvarn)
                        
                        # end va
                elif CFdicv[0] == 'vsw':
                    zvarn = 'soilLayer'
                    
                    dimt = varv.shape[1]
                    act, varv = gen.equal_units(gen.units_lunits(CFdicv[1]), varu, \
                      varv, ddt)
                    if gcm + zvarn in data:
                        gzvar = gcmdicv[3]
                        
                        zvar, dimz, zvarbnd = get_zvar(ovar, zvarn, gzvar)

                        data[gcm + '_soilLayerNlevs'] = dimz
                        data[gcm + '_soilLayer'] = zvar
                        data[gcm + '_soilLayerbnds'] = zvarbnd                        
                        
                        refdimz = dimz + 0
                        if 'ref_' + zvarn + 'Nlevs' not in data:
                            refzvarbnds = np.asarray(CFdicv0[2])
                            refdimz = refzvarbnds.shape[0]
                            refzvar = np.full((refdimz), 0.)
                            for iz in range(refdimz):
                                refzvar[iz] = 0.5*(refzvarbnds[iz,0]+refzvarbnds[iz,1])
                            data['ref_' + zvarn + 'Nlevs'] = refdimz
                            data['ref_' + zvarn] = refzvar
                            data['ref_' + zvarn + 'bnds'] = refzvarbnds

                        gNlevs = data[gcm + '_' + zvarn + 'Nlevs']
                        gzvar = data[gcm + '_' + zvarn]
                        gzvarbnds = data[gcm + '_' + zvarn + 'bnds']
                        refdimz = data['ref_' + zvarn + 'Nlevs']
                        refzvar = data['ref_' + zvarn]
                        refzvarbnds = data['ref_' + zvarn + 'bnds']
                        intrefz = []
                        weights = []
                        print (gcm)
                        intrefz, weights = gen.interpolate_layers(gzvarbnds, refzvarbnds, dbg=True)
                        data[gcm + '_int' + zvarn + '_i'] = intrefz
                        data[gcm + '_int' + zvarn + '_wgts'] = weights
                        #raise Exception('test ' + zvarn)
                        
                        # end vsw
                                
                print ('Lluis shapes varv', varv.shape)
                varn = varv.min(axis=spcdims)
                varx = varv.max(axis=spcdims)
                varm = varv.mean(axis=spcdims)
                varss = varv.std(axis=spcdims)
                varsum = varv.sum(axis=spcdims)
                varq05 = np.quantile(varv,0.05,axis=spcdims)
                varq25 = np.quantile(varv,0.25,axis=spcdims)
                varq50 = np.quantile(varv,0.5,axis=spcdims)
                varq75 = np.quantile(varv,0.75,axis=spcdims)
                varq95 = np.quantile(varv,0.95,axis=spcdims)
            
                varu = ovar.units
                data[indat] = fn
                data[indat + '_Nens'] = varv.shape[0]
                data[gcm+'_'+vn+'u'] = varu
                data[indat + '_min'] = varn
                data[indat + '_max'] = varx
                data[indat + '_mean'] = varm
                data[indat + '_std'] = varss
                data[indat + '_sum'] = varsum
                data[indat + '_q05'] = varq05
                data[indat + '_q25'] = varq25
                data[indat + '_q50'] = varq50
                data[indat + '_q75'] = varq75
                data[indat + '_q95'] = varq95
                
                # Mon values
                monint = data[indat+'_monint']
                timemon = data[indat+'_timemon']
                ints = monint['intervals']
                Nints = len(list(ints.keys()))
                # Removing empty last
                if ints[Nints-1] == -1: Nints = Nints-1
                if Nints != len(timemon):
                    print (indat, 'monint (', Nints, ') intervals:', monint['intervals'], '(', len(timemon),
                      ') timemon:', timemon)
                    raise Exception('different amount of times !!')

                varmonshape = list(varsum.shape)
                varmonshape[1] = Nints
                varsummon = np.full(tuple(varmonshape), 0.)
                varmeanmon = np.full(tuple(varmonshape), 0.)
                varslice = []
                for idim in range(len(varsum.shape)):
                    varslice.append(slice(0,varsum.shape[idim]))
                    
                for iint in range(Nints):
                    dicv = ints[iint]
                    #print ('  interval:', iint, '=', dicv)
                    varslice[1] = slice(dicv[1],dicv[2])
                    varsummon[:,iint,...] = np.sum(varsum[tuple(varslice)], axis=1)
                    varmeanmon[:,iint,...] = np.mean(varsum[tuple(varslice)], axis=1)
                data[indat + '_summon'] = varsummon
                data[indat + '_meanmon'] = varmeanmon
                print ('    Lluis shape varmon:', varsummon.shape, 'varsum', varsum.shape, 'timemon', len(timemon))

                if gcm + '_fcsts' not in data:
                    data[gcm + '_fcsts'] = [fcst]
                else:
                    dicv = data[gcm + '_fcsts']
                    dicv.append(fcst)
                    data[gcm + '_fcsts'] = dicv

            onc.close()
            
            # Getting the list of gcm
            if 'gcms' not in data:
                data['gcms'] = [gcm]
            else:
                dicv = data['gcms']
                if not gen.searchInlist(dicv, gcm):
                    dicv.append(gcm)
                    data['gcms'] = dicv
                        
            # Getting the list of forecasts
            if 'fcsts' not in data:
                data['fcsts'] = [fcst]
            else:
                dicv = data['fcsts']
                if not gen.searchInlist(dicv, fcst):
                    dicv.append(fcst)
                    data['fcsts'] = dicv
            ifile = ifile + 1
        # end of files
        if CFdicv[0] == 'vsw':
            data['maxNlevs'] = maxNlevs
        
        with open(objn, 'wb') as outp:
            pickle.dump(data, outp, pickle.HIGHEST_PROTOCOL)
            
    # Plotting
    print ('gcms:', data['gcms'])
    Ngcms = len(data['gcms'])

    fcsts = data['fcsts']
    Nfcsts = len(fcsts)
    fcsts.sort()
    print ('fcsts:', fcsts)
    
    if CFvn == 'vsw':
        maxNlevs = data['maxNlevs']
        refzvar = data['ref_soilLayer']
        refzvarbnds = data['ref_soilLayerbnds']
        Nlevs = refzvar.shape[0]
        print('refzvar:', refzvar, '|', Nlevs)
        statn = CFdicv[5]
    else:
        Nlevs = 1
        gNlevs = 2
        indivlevgcms = data['gcms']
        statn = CFdicv[5] + 'mon'
    print (CFvn, 'maxNlevs', maxNlevs)
    
    #if CFvn == 'vsw': raise Exception('test')
    
    # Looking for ilev-gcm
    levNgcm = {}
    if Nlevs > 1:
        for gcm in data['gcms']:
            if gcm + '_Nlevs' in data:
                gNlevs = data[gcm + '_Nlevs']
                if gNlevs == 1: continue
                for ilev in range(gNlevs):
                    if ilev+1 not in levNgcm:
                        levNgcm[str(ilev+1).zfill(2)+'_gcms'] = [gcm]
                        levNgcm[ilev+1] = 1
                    else:
                        dicv = levNgcm[str(ilev+1).zfill(2)+'_gcms']
                        dicv.append(gcm)
                        levNgcm[str(ilev+1).zfill(2)+'_gcms'] = dicv
                        levNgcm[ilev+1] = len(dicv)
            else:
                continue
        print (levNgcm)
    
    for ilev in range(Nlevs):
        if Nlevs == 1: levS = ''
        else: levS = str(ilev+1)
                        
        # median
        print ('  median ...')
        fign = 'figs/GSEPS_' + yearS + '_' + Name + '_' + CFvn + levS + '_median'
        fignS = fign + '.' + kfig
        if gscratch: sub.call('rm ' + fignS, shell=True)
        if not os.path.isfile(fignS): 

            Ncol, Nrow, NOpanels, dmer, dpar = drw.NcolNrow_figure(Nfcsts, kind='colfix,2')
            #Nrow = Nfcsts + 1
            #Ncol = 1
            print ('Nrow, Ncol:', Nrow, Ncol)
            fig, axmat = plt.subplots(Nrow, Ncol, figsize=figsizev, dpi=Ndpi)

            for ifcst in range(Nfcsts):
                fcst = fcsts[ifcst]
                fcstmonS = fcst[0:2]
                fcstdayS = fcst[2:4]
                monday = dt.date(int(yearS), int(fcstmonS), int(int(fcstdayS)))
                fcstS = monday.strftime("%b/%d")

                print ('  ' + fcst)
                iline = 0
                ax = plt.subplot(Nrow, Ncol, ifcst+1)

                for gcm in data['gcms']:
                    dicgcm = gcmdictionary[gcm]
                    gcmfcsts = data[gcm + '_fcsts']

                    if ifcst == 0:
                        print ('    ', gcmfcsts)

                    igcm = 0
                    if gen.searchInlist(gcmfcsts, fcst):
                        print ('    ' + gcm)
                        indat = gcm + '_' + fcst

                        Nens = data[indat + '_Nens']
                        time = data[indat + '_time']
                        timeu = data[indat + '_timeu']

                        if CFvn == 'tp':
                            time = data[indat + '_timemon']
                            varm = data[indat + '_' + CFdicv[5] + 'mon']
                        else:
                            time = data[indat + '_time']
                            varm = data[indat + '_' + CFdicv[5]]

                        if Nlevs > 1:
                            if ilev >= varm.shape[2]: continue
                            intrefz = data[gcm + '_intsoilLayer_i']
                            wghts = data[gcm + '_intsoilLayer_wgts']
                            zvarbnds = data[gcm + '_soilLayerbnds']
                            if CFvn == 'vsw':
                                print ('    averaging by vertical layers & weights')
                                izs = intrefz[ilev]
                                wgts = wghts[ilev]
                                Nzs = len(izs)
                                var0 = 0.
                                for iz in range(Nzs):
                                    var0 = var0 + varm[:,:,iz]*wgts[iz]
                                varm = var0 + 0.

                        print ('  range varm:', varm.min(), varm.max())

                        if iline == 0:
                            tpos, tlabs = drw.CFtimes_plot(time, timeu, tkind, tfmt)
                            Nxticks = len(tpos)

                        varm_em = np.quantile(varm, 0.5, axis=0)

                        if ifcst == 0:
                            iml = ax.plot(time, varm_em, dicgcm[2], color=dicgcm[1], \
                              label=dicgcm[0])
                        else:
                            iml = ax.plot(time, varm_em, dicgcm[2], color=dicgcm[1])
                        iline = iline + 1
                        igcm = igcm + 1
                    else:
                        if ifcst == 0:
                            iml = ax.plot([time[0],time[0]], [0.,0.], dicgcm[2], color=dicgcm[1], \
                              label=dicgcm[0])

                # end gcm

                ax.set_ylim(CFdicv[2], CFdicv[3])

                ax.set_xticks(tpos)
                ax.set_xticklabels(tlabs)
                #if dmer[ifcst] == 'bottom':
                #    ax.set_xticklabels(tlabs)
                #    ax.set_xlabel(tlabel)
                #else:
                #    ax.set_xticklabels(['']*Nxticks)

                if dpar[ifcst] != 'left':
                    yticks = ax.get_yticks()
                    Nyticks = len(yticks)
                    ax.set_yticklabels(['']*Nyticks)
                else:
                    ax.set_ylabel(gen.units_lunits(CFdicv[1]))

                ax.set_title(fcstS, fontsize=8)

                if ifcst == 0:
                    ax.legend(fontsize=6, ncol=2)

                ax.tick_params(axis='both', which='major', labelsize=6)

            # end fcsts
            plt.subplots_adjust(wspace=0.2, hspace=0.6)

            if Nlevs > 1:
                fig.suptitle('GSEPS ' + NameS + ' ' + CFdicv[0] + levS + statn + ' (' + \
                  str(refzvarbnds[ilev,0]) + ',' + str(refzvarbnds[ilev,1]) + ' m) $ENS_{median}$ ' + yearS)
            else:
                fig.suptitle('GSEPS ' + NameS + ' ' + CFdicv[0] + statn + ' $ENS_{median}$ ' + yearS)

            drw.output_kind(kfig, fign, True)

        # gcm median
        print ('  gcm median ...')
        fign = 'figs/GSEPS_' + yearS + '_' + Name + '_' + CFvn + levS + '_gcm_median'
        fignS = fign + '.' + kfig
        if gscratch: sub.call('rm ' + fignS, shell=True)
        if not os.path.isfile(fignS):

            Ncol, Nrow, NOpanels, dmer, dpar = drw.NcolNrow_figure(Ngcms, kind='colfix,2')
            fig, axmat = plt.subplots(Nrow, Ncol, figsize=figsizev, dpi=Ndpi)

            igcm = 0
            for gcm in data['gcms']:
                dicgcm = gcmdictionary[gcm]

                ax = plt.subplot(Nrow, Ncol, igcm+1)

                gcmfcsts = data[gcm + '_fcsts']
                Ngfcsts = len(gcmfcsts)
                print ('    ', gcm ,':', gcmfcsts)
                
                # Aggregation by levels
                if Nlevs > 1:
                    if gcm + '_Nlevs' in data:
                        refdimz = data['ref_soilLayerNlevs']
                        intrefz = data[gcm + '_intsoilLayer_i']
                        wghts = data[gcm + '_intsoilLayer_wgts']
                        zvarbnds = data[gcm + '_soilLayerbnds']

                        izdims = intrefz[ilev]
                        Nizdims = len(izdims)
                        if len(izdims) > 1:
                            zslice = slice(izdims[0], izdims[Nizdims-1])
                        else:
                            zslice = list(izdims)
                else:
                    zslice = [0]

                for ifcst in range(Ngfcsts):
                    fcst = gcmfcsts[ifcst]
                    fcstmonS = fcst[0:2]
                    fcstdayS = fcst[2:4]
                    monday = dt.date(int(yearS), int(fcstmonS), int(int(fcstdayS)))
                    fcstS = monday.strftime("%b/%d")

                    print ('  ' + fcst)
                    iline = 0

                    indat = gcm + '_' + fcst

                    Nens = data[indat + '_Nens']
                    time = data[indat + '_time']
                    timeu = data[indat + '_timeu']

                    if ifcst == 0:
                        alltime = list(time)
                        timex = time.max()
                    else:
                        dimt = time.shape[0]
                        ltime = list(time)
                        itx = ltime.index(timex)
                        alltime = alltime + ltime[itx+1:dimt]
                        timex = ltime[dimt-1]

                    if CFvn == 'tp':
                        time = data[indat + '_timemon']
                        varm = data[indat + '_'  + CFdicv[5] + 'mon']
                    else:
                        time = data[indat + '_time']
                        varm = data[indat + '_' + CFdicv[5]]
                    if Nlevs > 1:
                        varslice = [slice(0,varm.shape[0])]
                        varslice.append(slice(0,varm.shape[1]))
                        varslice.append(zslice)
                        if ilev >= varm.shape[2]: continue
                        if CFvn == 'vsw':
                            print ('    averaging by vertical layers & weights')
                            izs = intrefz[ilev]
                            wgts = wghts[ilev]
                            Nzs = len(izs)
                            var0 = 0.
                            for iz in range(Nzs):
                                var0 = var0 + varm[:,:,iz]*wgts[iz]
                            varm = var0 + 0.

                        print ('  range varm:', varm.min(), varm.max())
                    
                    varm_em = np.quantile(varm, 0.5, axis=0)

                    colv = gen.modify_color(dicgcm[1], 'hex', 8*ifcst, 'darken')

                    if igcm == 0:
                        iml = ax.plot(time, varm_em, dicgcm[2], color=colv, \
                          label=fcstS)
                    else:
                        iml = ax.plot(time, varm_em, dicgcm[2], color=colv)
                    iline = iline + 1

                # end fcsts
                alldimt = len(alltime)
                print ('    alltimex:', alltime[alldimt-1])
                if Ngfcsts > 5 or alltime[alldimt-1] > 76*365:
                    typos, tylabs = drw.CFtimes_plot(alltime, timeu, tykind, tyfmt)
                    Nyxticks = len(typos)
                else:
                    typos = [alltime[0]]
                    tylabs = [yearS]
                tpos, tlabs = drw.CFtimes_plot(alltime, timeu, tkind, tfmt)
                Nxticks = len(tpos)

                ax.set_ylim(CFdicv[2], CFdicv[3])

                ax.set_xticks(typos)
                ax.set_xticklabels(tylabs)
                ax.set_xticks(tpos, minor=True)
                ax.set_xticklabels(tlabs, minor=True)

                if dpar[igcm] != 'left':
                    yticks = ax.get_yticks()
                    Nyticks = len(yticks)
                    ax.set_yticklabels(['']*Nyticks)
                else:
                    ax.set_ylabel(gen.units_lunits(CFdicv[1]))

                ax.set_title(dicgcm[0], fontsize=8)

                if igcm == 0:
                    ax.legend(fontsize=6, ncol=2)

                ax.tick_params(axis='both', which='major', labelsize=8)
                ax.tick_params(axis='both', which='minor', labelsize=6)
                igcm = igcm + 1

            # end gcms
            plt.subplots_adjust(wspace=0.2, hspace=0.6)

            if Nlevs > 1:
                fig.suptitle(gcm + ' GSEPS ' + NameS + ' ' + CFdicv[0] + levS + statn + ' (' + \
                  str(refzvarbnds[ilev,0]) + ',' + str(refzvarbnds[ilev,1]) + ' m) $ENS_{median}$ ' + yearS)
            else:
                fig.suptitle(gcm + ' GSEPS ' + NameS + ' ' + CFdicv[0] + statn + ' $ENS_{median}$ ' + yearS)

            drw.output_kind(kfig, fign, True)

        # end level
        #raise Exception ('level')

    # end variable

