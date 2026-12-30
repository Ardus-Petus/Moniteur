# chrome_Playwright.py
import re
import os
from playwright.sync_api import sync_playwright, Page, Locator
from Monitor.core.chrome import Chrome, DOWNLOAD_DIR, port_num
from typing import Any, Generator

# ============================================================
# PageEx : wrapper Selenium-like
# ============================================================
class PageEx:
    def __init__(self, page: Page):
        self._page = page

    def locator(self, selector: str, **kwargs: Any) -> Locator:
        return self._page.locator(selector, **kwargs)

    def goto(self, url: str) -> None:
        self._page.goto(url)

    def wait_for_url(self, pattern: Any, timeout: int) -> None:
        self._page.wait_for_url(pattern, timeout=timeout)

    def __getattr__(self, name: str) -> Any:
        return getattr(self._page, name)

# ============================================================
# ILocator Playwright — API Selenium-like + click() fiable
# ============================================================
class ILocator:
    # `page` est en pratique le ChromeDriver qui crée le locator, d'où le type Any
    def __init__(self, page: Any, locator: Locator):
        self.page = page
        self.locator = locator

    # --- API Selenium-like ---
    @property
    def text(self) -> str:
        return self.locator.inner_text()

    def click(self) -> None:
        self.locator.evaluate("(el) => el.click()")

    def get_attribute(self, name: str) -> str:
        return self.locator.get_attribute(name) or ""

    @property
    def inner_html(self) -> str:
        return self.locator.inner_html()

    @property
    def outer_html(self) -> str:
        return self.locator.evaluate("(el) => el.outerHTML", self.locator)

    # --- Recherche relative ---
    def findElement(self, selector: str) -> "ILocator":
        return ILocator(self.page, self.locator.locator(selector))

    def findElements(self, selector: str) -> list["ILocator"]:
        loc = self.locator.locator(selector)
        return [ILocator(self.page, l) for l in loc.all()]

    # --- Indexation / itération ---
    def __getitem__(self, index: int) -> "ILocator":
        return ILocator(self.page, self.locator.nth(index))

    def __len__(self) -> int:
        return self.locator.count()

    def __iter__(self) -> Generator["ILocator", None, None]:
        return (ILocator(self.page, l) for l in self.locator.all())

    # --- clear / send_keys / set_value ---
    def clear(self) -> None:
        self.locator.fill("")

    def send_keys(self, text: str) -> None:
        self.locator.type(text)

    def set_value(self, value: str) -> None:
        try:
            self.locator.fill(value)
        except Exception:
            self.locator.evaluate("""(el, val) => {
                el.value = val;
                el.dispatchEvent(new Event('input', { bubbles: true }));
            }""", value)

    
# ============================================================
# ChromeDriver Playwright — dérivé de Chrome
# ============================================================
class ChromeDriver(Chrome):
    def __init__(self, url: str):
        super().__init__(url)

        self.pw = sync_playwright().start()
        self.browser = self.pw.chromium.connect_over_cdp(f"http://127.0.0.1:{port_num}")
        self.context = self.browser.contexts[0]

        pages = self.context.pages
        self.page = PageEx(pages[0]) if pages else PageEx(self.context.new_page())

        if url:
            self.page.goto(url)

        self._window_stack: list[PageEx] = []

    # ============================================================
    # findElement / findElements
    # ============================================================
    def findElement(self, selector: str, base: Any = None) -> ILocator:
        root: Any = self.page if base is None else base.locator
        if selector.startswith("//") or selector.startswith(".//"):
            selector = f"xpath={selector}"
        loc = root.locator(selector)
        if loc.count() == 0:
            raise ValueError(f"No element found for selector: {selector}")
        return ILocator(self, loc)

    def findElements(self, selector: str, base: Any = None) -> list[ILocator]:
        if selector.startswith("//") or selector.startswith(".//"):
            selector = f"xpath={selector}"

        root: Any = self.page if base is None else base.locator
        handles = root.locator(selector).element_handles()

        return [
            ILocator(self, root.locator(f"{selector} >> nth={i}"))
            for i in range(len(handles))
        ]

    def findCells(self, base: Any = None) -> list[ILocator]:
        return self.findElements("td", base)

    def get(self, url: str) -> None:
        self.page.goto(url)

    @property
    def current_url(self) -> str:
        # return self.page.evaluate("() => location.href")
        return self.page.url

    # ============================================================
    # waitFor — version Playwright officielle
    # ============================================================
    def waitFor(self, url: str, delay: int) -> str:
        pattern = re.compile(url)
        self.page.wait_for_url(pattern, timeout=delay * 1000)
        # self.page.wait_for_load_state("domcontentloaded")
        return self.page.url

    # ============================================================
    # Fenêtres / onglets — identique à Selenium
    # ============================================================
    def new_window(self, type_: str = "tab") -> None:
        self._window_stack.append(self.page)
        new_page = self.context.new_page()
        self.page = PageEx(new_page)

    def switch_to_new_window(self) -> None:
        pages = self.context.pages
        if len(pages) > 1:
            self.page = PageEx(pages[-1])

    def get_back_to_original_window(self) -> None:
        if self._window_stack:
            self.page = self._window_stack.pop()

    def close_window(self) -> None:
        self.page.close()
        if self._window_stack:
            self.page = self._window_stack.pop()
            return
        pages = self.context.pages
        if pages:
            self.page = PageEx(pages[-1])

    # ============================================================
    # execute_script Selenium-like
    # ============================================================
    def execute_script(self, script: str, *args: Any)-> Any:
        """
        Exécute un script Selenium-style dans Playwright.
        - Convertit arguments[n] → argN uniquement si nécessaire
        - Ne transforme PAS les scripts déjà au format JS Playwright
        - Convertit ILocator → ElementHandle
        """

        # ============================================================
        # 1) Conversion automatique des ILocator → ElementHandle
        # ============================================================
        fixed_args: list[Any] = []
        for a in args:
            if hasattr(a, "locator"):  # ton wrapper ILocator
                fixed_args.append(a.locator.element_handle())
            else:
                fixed_args.append(a)

        # ============================================================
        # 2) Détection des scripts Selenium (arguments[n])
        # ============================================================
        pattern = r"arguments\[(\d+)\]"
        matches = list(re.finditer(pattern, script))

        # ------------------------------------------------------------
        # CAS 1 : script Selenium → conversion obligatoire
        # ------------------------------------------------------------
        if matches:
            max_index = max(int(m.group(1)) for m in matches)

            if max_index >= len(fixed_args):
                raise ValueError(
                    f"execute_script: script demande arguments[{max_index}] "
                    f"mais seulement {len(fixed_args)} args fournis."
                )

            # Réécriture arguments[n] → argN
            rewritten = script
            for m in matches:
                idx = int(m.group(1))
                rewritten = rewritten.replace(f"arguments[{idx}]", f"arg{idx}")

            # Multi-lignes → bloc { ... }
            multiline = "\n" in rewritten or ";" in rewritten
            params = ", ".join(f"arg{i}" for i in range(max_index + 1))

            if multiline:
                final_script = f"({params}) => {{ {rewritten} }}"
            else:
                final_script = f"({params}) => {rewritten}"

            return self.page.evaluate(final_script, *fixed_args)

        # ------------------------------------------------------------
        # CAS 2 : script déjà au format JS Playwright → PAS de conversion
        # ------------------------------------------------------------
        return self.page.evaluate(script, *fixed_args)
    # ============================================================
    # Téléchargement
    # ============================================================
    def download(self, bouton: ILocator) -> str:
        for f in os.listdir(DOWNLOAD_DIR):
            os.remove(os.path.join(DOWNLOAD_DIR, f))
        # self.execute_script("arguments[0].click();", bouton)
        bouton.click()
        download = self.page.wait_for_event("download")
        download.save_as(os.path.join(DOWNLOAD_DIR, "download"))
        return os.path.join(DOWNLOAD_DIR, "download")

    def terminate(self) -> None:
        try:
            # Fermer la page active
            if hasattr(self, "page") and self.page:
                try:
                    self.page.close()
                except:
                    pass

            # Fermer le contexte
            if hasattr(self, "context") and self.context:
                try:
                    self.context.close()
                except:
                    pass

            # # Fermer le browser Playwright
            # if hasattr(self, "browser") and self.browser:
            #     try:
            #         self.browser.close()
            #     except:
            #         pass

            # Arrêter Playwright
            if hasattr(self, "pw") and self.pw:
                try:
                    self.pw.stop()
                except:
                    pass

        finally:
            # Tuer chrome.exe lancé par la classe Chrome
            super().__del__()
