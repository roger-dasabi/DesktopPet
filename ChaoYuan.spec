a = Analysis(['main.py'], datas=[('data','data'),('assets','assets')], hiddenimports=['win32timezone'])
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, a.binaries, a.datas, name='ChaoYuanDesktopPet',
          console=False, icon='assets/ChaoYuan.ico', upx=False)

