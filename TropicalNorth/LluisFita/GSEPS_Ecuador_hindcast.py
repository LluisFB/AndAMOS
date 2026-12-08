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

mainn = 'GSEPS_Ecuador_hindcast'

# Copernius forum: https://forum.ecmwf.int/t/seasonal-forecast-data-soillayer-values-for-each-model/13242/2

# https://confluence.ecmwf.int/display/CKB/C3S+Seasonal+Forecasts
# https://confluence.ecmwf.int/display/CKB/Description+of+System9-v20250101+C3S+contribution#:~:text=Soil%20levels%20(layers)

# /nfsexports/datos/MOD/Copernicus/GSEPS/ECMWF/practot/hindcast_climate_mean_monthly_mean/1981-2024/0101
#    GSEPS_SA_sfcECMWF_1981-2024_practot_01-06mon_ensMEAN.nc
#    GSEPS_SA_sfcECMWF_1981-2024_practot_01-06mon_ens.nc

infold = '/datos/MOD/Copernicus/GSEPS/'
Mfold = 'hindcast_climate_mean_monthly_mean/1981-2024/'

gcm = 'ECMWF'
Hfilen = 'GSEPS_SA_sfcECMWF_1981-2024'
Mfilen = '01-06mon'
Tfilen = '.nc'

Name = 'ECdams'

#varns = ['practot', 'swvl']
varns = ['practot']

# Dictionary of domains of analysis
#   [domainName]: {'nameS': [DomainNameInFigure], 'tp': [min,max,maxindiv], 'vsw':[min,max,maxindiv],
#     'lonlatbox': [CENTlon,CENTlat,dlon,dlat]}
Namelimits = {
  'Ecuador': {'nameS': 'Ecuador', 'tprate': [0., 25000., 30000.], 'vsw': [0.05, 0.45, 0.5],     \
    'tas': [280., 310., 310.], 'lonlatbox': [-78.534035, -1.273542, 3.,3.]},
  'ECdams': {'nameS': 'Ecuador dams', 'tprate': [0., 2.e-6, 2.e-6], 'vsw': [0.01, 0.45, 0.5], \
    'tas': [280., 310., 310.], 'lonlatbox': [-78.5, -2.5, 1., 1.]}
}

namedicv = Namelimits[Name]

# Dictionary for the variables
#   [filevarn]: [CFvarn, unitsref, min, max, indivmax, stats, filename]
CFvarnsHmean = {
  't2m': ['tas', 'K', namedicv['tas'][0], namedicv['tas'][1], namedicv['tas'][2], 'mean'],      \
  'practot': ['pr', 'kgm-2s-1', namedicv['tprate'][0], namedicv['tprate'][1], namedicv['tprate'][2], \
    'sum', 'tprate'], \
  'swvl': ['vsw', 'm**3m**-3', namedicv['vsw'][0], namedicv['vsw'][1], namedicv['vsw'][2], 'mean']
}

yearS = '2024'
fcst = '0101'
fcstmonS = fcst[0:2]
fcstdayS = fcst[2:4]
monday = dt.date(int(yearS), int(fcstmonS), int(int(fcstdayS)))
fcstS = monday.strftime("%b/%d")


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
#######    #######
## MAIN
    #######
NameS = namedicv['nameS']
lonlat = namedicv['lonlatbox']

Eccent = [lonlat[0], lonlat[1]]
dlon = lonlat[2]
dlat = lonlat[3]
lonlatbox = [Eccent[0]-dlon, Eccent[1]-dlat, Eccent[0]+dlon, Eccent[1]+dlat]

dicgcm = gcmdictionary[gcm]

for vn in varns:
    CFdicv = CFvarnsHmean[vn]
       
    CFvn = CFdicv[0]
    vfilen = CFdicv[6]
    statn = CFdicv[5]
    
    fign = 'figs/Hfilen' + '_' + gcm + '_' + Mfold.replace('/', '_') + CFvn
    
    filen0 = infold + gcm + '/' + vn + '/' + Mfold + '/' + fcst + '/' + Hfilen + '_' + vn + '_' + \
      Mfilen + '_ensMEAN' + Tfilen
    filen1 = infold + gcm + '/' + vn + '/' + Mfold + '/' + fcst + '/' + Hfilen + '_' + vn + '_' + \
      Mfilen + '_ens' + Tfilen
    
    onc0 = NetCDFFile(filen0, 'r')
    onc1 = NetCDFFile(filen1, 'r')
                
    otime0 = onc0.variables['forecastMonth']
    timeu0 = 'days since 1979-' + str(int(otime0.units)).zfill(2) + '-01 00:00:00'
    otime0 = np.arange(6)*30+15.

    ireft0 = 0 
    time0 = otime0[:]
    print (time0)

    dimt0 = time0.shape[0]
    timeref0 = gen.coincident_CFtimes(time0, reftimeu, timeu0)
    
    if vn == varns[0]:
        tpos, tlabs = drw.CFtimes_plot(timeref0, timeu0, tkind, tfmt)

    otime1 = onc1.variables['forecastMonth']
    timeu1 = 'days since 1979-' + str(int(otime1.units)).zfill(2) + '-01 00:00:00'
    otime1 = np.arange(6)*30+15.

    ireft1 = 0 
    time1 = otime1[:]

    dimt1 = time1.shape[0]
    timeref1 = gen.coincident_CFtimes(time1, reftimeu, timeu1)

    olon = onc0.variables['longitude']
    olat = onc0.variables['latitude']

    lon1D = olon[:]
    lat1D = olat[:]

    lon,lat = np.meshgrid(lon1D,lat1D)

    [iSW, jSW], distSW = gen.mindist(lon,lat,lonlatbox[0],lonlatbox[1])
    [iNE, jNE], distNE = gen.mindist(lon,lat,lonlatbox[2],lonlatbox[3])

    if jSW > jNE:
        jSWb = jSW + 0
        jSW = jNE + 0
        jNE = jSWb + 0
                    
    ovar0 = onc0.variables[vfilen]
    rank0 = len(ovar0.shape)
    varu0 = ovar0.units

    ovar1 = onc1.variables[vfilen]
    rank1 = len(ovar1.shape)
    varu1 = ovar1.units

    print ('Lluis shape ovar0', ovar0.shape, 'ovar1', ovar1.shape)
    print ('Lluis dims ovar0', ovar0.dimensions, 'ovar1', ovar1.dimensions)
    
    print ('Lluis shape ovar0', ovar0.shape, 'rank0', rank0)            
    if rank0 == 4 or rank0 == 5:
        if CFdicv[0] == 'vsw':
            # Getting all layers
            varv0 = ovar0[:,:,:,jSW:jNE+1,iSW:iNE+1]
            spcdims = (3,4)
        else:
            varv0 = ovar0[:,:,jSW:jNE+1,iSW:iNE+1]                        
            spcdims = (2,3)
    else:
        ldims = list(ovar0.dimensions)
        if gen.searchInlist(ldims, 'number'):
            print (ovar0.dimensions)    
            print ('  I do not know how to proceed to get ensemble values for Ecuador')
            raise Exception('  wrong rangk', rank0)
        else:
            print ('  No ensemble !!')
            dimt = ovar0.shape[1]
            dimy = jNE-jSW+1
            dimx = iNE-iSW+1
            if CFdicv[0] == 'vsw':
                # Getting all layers
                dimz = ovar0.shape[2]
                varv0 = np.full((1,dimt0,dimz,dimy,dimx), 0.)
                varv0[0,:,:,:] = ovar0[0,:,:,jSW:jNE+1,iSW:iNE+1]
                spcdims = (3,4)
            else:
                varv0 = np.full((dimt0,dimy,dimx), 0.)
                varv0[:,:,:] = ovar0[:,jSW:jNE+1,iSW:iNE+1]
                varv0[:,:,:] = ovar0[:,jSW:jNE+1,iSW:iNE+1]                        
                spcdims = (1,2)
                               
    print ('Lluis shapes varv0', varv0.shape)
    varn0 = varv0.min(axis=spcdims)
    varx0 = varv0.max(axis=spcdims)
    varm0 = varv0.mean(axis=spcdims)
    varss0 = varv0.std(axis=spcdims)
    varsum0 = varv0.sum(axis=spcdims)
    varq050 = np.quantile(varv0,0.05,axis=spcdims)
    varq250 = np.quantile(varv0,0.25,axis=spcdims)
    varq500 = np.quantile(varv0,0.5,axis=spcdims)
    varq750 = np.quantile(varv0,0.75,axis=spcdims)
    varq950 = np.quantile(varv0,0.95,axis=spcdims)
            
    varu0 = ovar0.units

    onc0.close()
            
    print ('Lluis shape ovar1', ovar1.shape, 'rank1', rank1)
    Nens = ovar1.shape[0]
            
    if rank1 == 4 or rank1 == 5:
        if CFdicv[0] == 'vsw':
            # Getting all layers
            varv1 = ovar1[:,:,:,jSW:jNE+1,iSW:iNE+1]
            spcdims = (3,4)
        else:
            varv1 = ovar1[:,:,jSW:jNE+1,iSW:iNE+1]                        
            spcdims = (2,3)
    else:
        ldims = list(ovar1.dimensions)
        if gen.searchInlist(ldims, 'number'):
            print (ovar1.dimensions)    
            print ('  I do not know how to proceed to get ensemble values for Ecuador')
            raise Exception('  wrong rangk', rank1)
        else:
            print ('  No ensemble !!')
            dimt = ovar1.shape[1]
            dimy = jNE-jSW+1
            dimx = iNE-iSW+1
            if CFdicv[0] == 'vsw':
                # Getting all layers
                dimz = ovar1.shape[2]
                varv1 = np.full((1,dimt1,dimz,dimy,dimx), 0.)
                varv1[0,:,:,:] = ovar1[0,:,:,jSW:jNE+1,iSW:iNE+1]
                spcdims = (3,4)
            else:
                varv1 = np.full((1,dimt1,dimy,dimx), 0.)
                varv1[0,:,:,:] = ovar1[0,:,jSW:jNE+1,iSW:iNE+1]
                varv1[0,:,:,:] = ovar1[0,:,jSW:jNE+1,iSW:iNE+1]                        
                spcdims = (2,3)

    if CFdicv[0] == 'tp':
        dvarv1 = varv1*0.
        dvarv1[:,1:dimt1,...] = varv1[:,1:dimt1,...] - varv1[:,0:dimt1-1,...]
        act, varv1 = gen.equal_units(gen.units_lunits(CFdicv[1]), varu1, \
          dvarv1, ddt1)
                                
    print ('Lluis shapes varv1', varv1.shape)
    varn1 = varv1.min(axis=spcdims)
    varx1 = varv1.max(axis=spcdims)
    varm1 = varv1.mean(axis=spcdims)
    varss1 = varv1.std(axis=spcdims)
    varsum1 = varv1.sum(axis=spcdims)
    varq051 = np.quantile(varv1,0.05,axis=spcdims)
    varq251 = np.quantile(varv1,0.25,axis=spcdims)
    varq501 = np.quantile(varv1,0.5,axis=spcdims)
    varq751 = np.quantile(varv1,0.75,axis=spcdims)
    varq951 = np.quantile(varv1,0.95,axis=spcdims)
            
    varu1 = ovar1.units

    onc1.close()
    
    print ('extremes var0 min:', varsum0.min(), 'max:', varsum0.max())
    print ('extremes var1 min:', varsum1.min(), 'max:', varsum1.max())

    # Plotting 
    dpar = ['left']
    
    Nrow = 1 
    Ncol = 1
    fig, axmat = plt.subplots(Nrow,Ncol)
    
    ifig = 1
    ax = plt.subplot(Nrow, Ncol, ifig)
    for iens in range(Nens-1):
        colv = gen.modify_color(dicgcm[1], 'hex', 8*iens, 'darken')
        if iens == 0:
            ax.plot(timeref1, varsum1[iens,:], '-', color=colv, label='iens0')
        else:
            ax.plot(timeref1, varsum1[iens,:], '-', color=colv)
    ax.plot(timeref1, varsum0[:], '-', color=dicgcm[1], label='mean')
    
    ax.set_ylim(CFdicv[2], CFdicv[3])

    ax.set_xticks(tpos)
    ax.set_xticklabels(tlabs)

    if dpar[ifig-1] != 'left':
        yticks = ax.get_yticks()
        Nyticks = len(yticks)
        ax.set_yticklabels(['']*Nyticks)
    else:
        ax.set_ylabel(gen.units_lunits(CFdicv[1]))

    ax.set_title(fcstS, fontsize=8)

    if ifig-1 == 0:
        ax.legend(fontsize=6, ncol=2)

    ax.tick_params(axis='both', which='major', labelsize=6)

    # end fcst
    plt.subplots_adjust(wspace=0.2, hspace=0.6)

    #if Nlevs > 1:
    #    fig.suptitle('GSEPS ' + gcm + ' ' + NameS + ' ' + CFdicv[0] + levS + statn + ' (' + \
    #      str(refzvarbnds[ilev,0]) + ',' + str(refzvarbnds[ilev,1]) + ' m) ' + yearS)
    #else:
    #    fig.suptitle('GSEPS ' + gcm + ' ' + NameS + ' ' + CFdicv[0] + levS + statn + \
    #      ' ' + yearS)
    fig.suptitle('Hindcast monthly mean GSEPS ' + gcm + ' ' + NameS + ' ' + CFdicv[0] + statn + ' 1989-2004')

    drw.output_kind(kfig, fign, True)

            
    
    
    
    # end variable

