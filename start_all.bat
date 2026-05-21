@echo off
setlocal EnableExtensions EnableDelayedExpansion

cd /d "%~dp0"

echo ===================================
echo 启动项目中...
echo ===================================

rem 启动后端服务
echo [1/2] 启动后端服务...
start "Backend Server" cmd /c "cd backPy && start_backend_fixed.bat"

rem 等待后端服务启动
ping 127.0.0.1 -n 5 >nul

rem 启动前端服务
echo [2/2] 启动前端服务...
start "Frontend Server" cmd /c "cd frontend && npm run dev"

echo ===================================
echo 项目启动完成！
echo 后端服务地址: http://localhost:8080
echo 前端服务地址: http://localhost:5173
echo ===================================

pause
