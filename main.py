import sys

from preflight import check_environment, format_report, has_required_failure
from utils.logger import setup_logging


def main():
    # Setup inicial de log
    logger = setup_logging("OptimizerSystems", "LogsOptimizerSystems")
    logger.info("Iniciando OptimizerSystems Pro...")

    checks = check_environment()
    report = format_report(checks)
    logger.info("Verificação de pré-requisitos:\n%s", report)

    if has_required_failure(checks):
        _show_startup_message(
            "O OptimizerSystems não pode ser iniciado porque há pré-requisitos ausentes.",
            report,
            error=True,
        )
        sys.exit(1)

    warnings = [check for check in checks if not check.ok and not check.required]
    if warnings:
        _show_startup_message(
            "O aplicativo será iniciado, mas alguns recursos podem ficar indisponíveis.",
            "Pré-requisitos verificados:\n\n" + report,
            error=False,
        )

    # Importação tardia para que dependências ausentes gerem uma mensagem clara,
    # em vez de um traceback antes da verificação de ambiente.
    from gui.app import OptimizerApp

    app = OptimizerApp()
    app.mainloop()


def _show_startup_message(summary: str, report: str, *, error: bool) -> None:
    try:
        from tkinter import messagebox

        function = messagebox.showerror if error else messagebox.showwarning
        function("OptimizerSystems", f"{summary}\n\n{report}")
    except Exception:
        # O log continua sendo a fonte de diagnóstico caso o Tkinter não esteja
        # disponível ou não consiga criar uma janela.
        return


if __name__ == "__main__":
    main()
