@echo off
REM Calibrations Volterra-Bergomi pour la nuit (double-cliquer ou lancer depuis n'importe quel dossier).
REM Chaque bloc écrit ses fichiers au fur et à mesure : on peut tout arrêter (Ctrl+C) sans perdre ce qui est fini.
cd /d "%~dp0"
if not exist results\logs mkdir results\logs
echo [%date% %time%] 1/5 toute la plage, rho=-0.7 > results\logs\run_all.log
python run_calibration.py --range full  --rho -0.7 --N 80000 --minutes 60 > results\logs\calib_full_rho0.7.log 2>&1
echo [%date% %time%] 2/5 maturites courtes, rho=-0.7 >> results\logs\run_all.log
python run_calibration.py --range short --rho -0.7 --N 80000 --minutes 45 > results\logs\calib_short_rho0.7.log 2>&1
echo [%date% %time%] 3/5 toute la plage, rho=-0.9 >> results\logs\run_all.log
python run_calibration.py --range full  --rho -0.9 --N 80000 --minutes 30 > results\logs\calib_full_rho0.9.log 2>&1
echo [%date% %time%] 4/5 toute la plage, rho=-0.5 >> results\logs\run_all.log
python run_calibration.py --range full  --rho -0.5 --N 80000 --minutes 30 > results\logs\calib_full_rho0.5.log 2>&1
echo [%date% %time%] 5/5 toute la plage, rho libre >> results\logs\run_all.log
python run_calibration.py --range full --free_rho --N 80000 --minutes 30 > results\logs\calib_full_rholibre.log 2>&1
echo [%date% %time%] fini >> results\logs\run_all.log
