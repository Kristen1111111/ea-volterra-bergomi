@echo off
REM Deuxieme serie : estimateur conditionnel (Romano-Touzi) + fenetre de strikes 0.1*sqrt(T).
REM Attend la fin de run_all.bat (ligne "fini" dans results\logs\run_all.log), puis enchaine.
cd /d "%~dp0"
if not exist results\logs mkdir results\logs
:attente
findstr /C:"] fini" results\logs\run_all.log >nul 2>&1 || (timeout /t 60 /nobreak >nul & goto attente)
echo [%date% %time%] 6/8 toute la plage, rho=-0.7, conditionnel >> results\logs\run_all.log
python run_calibration.py --estimator cond --hfac 0.1 --range full  --rho -0.7 --N 80000 --minutes 60 > results\logs\calib_full_rho0.7_cond.log 2>&1
echo [%date% %time%] 7/8 maturites courtes, rho=-0.7, conditionnel >> results\logs\run_all.log
python run_calibration.py --estimator cond --hfac 0.1 --range short --rho -0.7 --N 80000 --minutes 45 > results\logs\calib_short_rho0.7_cond.log 2>&1
echo [%date% %time%] 8/8 toute la plage, rho libre, conditionnel >> results\logs\run_all.log
python run_calibration.py --estimator cond --hfac 0.1 --range full --free_rho --N 80000 --minutes 30 > results\logs\calib_full_rholibre_cond.log 2>&1
echo [%date% %time%] fini (conditionnel) >> results\logs\run_all.log
