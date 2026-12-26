這個倉處用於存儲從thinkspeak獲得的數據 網頁端可以看到每次收集到的數據
.env檔案可以輸入api金鑰用於連接
網頁開啟方法:到codespace終端機輸入python -m http.server 5500即可啟動
如要獲得最新一天的數據 終端機輸入python fetch_data.py --push 即可獲得最新的數據(thinkspeak_data.csv) 並自動提交且git上倉儲
如有想輸入的數值 write_thinkspeak可以自訂輸入 
made by 41223215

