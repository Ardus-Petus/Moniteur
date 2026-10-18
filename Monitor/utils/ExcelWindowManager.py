import win32com.client as win32
import win32gui
import win32con
import time
import Monitor.utils.winmgt as winmgt

class ExcelWindowManager:
    def __init__(self):
        self.appli, self.excel_was_running = self._get_excel_instance()
        assert self.appli is not None
        self.saved_state = None
        self.hwnd = None

    # ---------------------------------------------------------
    # Récupération instance Excel + indicateur
    # ---------------------------------------------------------
    def _get_excel_instance(self) -> tuple[win32.CDispatch, bool]:
        try:
            app: win32.CDispatch = win32.GetActiveObject("Excel.Application") # type: ignore
            return app, True   # ✔️ Excel existait déjà #type: ignore
        except Exception:
            app: win32.CDispatch = win32.Dispatch("Excel.Application") #type: ignore
            return app, False  # ✔️ Excel vient d'être créé             

    # Récupérer le hwnd
    def get_hwnd(self) -> int:
        return win32gui.FindWindow(None, self.appli.Caption)
    
    # ---------------------------------------------------------     
    # Maximiser la fenêtre
    # ---------------------------------------------------------     
    def maximize(self)-> None: 
       win32gui.ShowWindow(self.hwnd, win32con.SW_RESTORE) 
       time.sleep(0.1)
       win32gui.ShowWindow(self.hwnd, win32con.SW_MAXIMIZE)
       
    def cascade(self) -> None:
        list_hwnds = [win.Hwnd for win in self.appli.Windows]
        dx = 100
        dy = 100
        screen_width, screen_height = winmgt.get_screen_size()
        width = screen_width - dx*len(list_hwnds)
        height = screen_height - dy*len(list_hwnds)
        for i, hwnd in enumerate(list_hwnds):
            winmgt.setWindowPos(hwnd, dx*i, dy*i, width, height)
 