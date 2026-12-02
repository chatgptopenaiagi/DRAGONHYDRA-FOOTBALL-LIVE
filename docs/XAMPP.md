# Local XAMPP bridge

Install the wheel in a dedicated Windows Python environment with read access to the program and write access to the intended product data directory. From the source checkout run tools/deploy-xampp.ps1 -DocumentRoot <htdocs> -Python <venv/python.exe> -State <private-data-directory> in PowerShell 7. Open http://localhost/dragonhydra-football-live/.

The deployment copies only the UI, PHP bridge and generated local configuration. The PHP entry point launches a fixed Python module with a fixed argument list and sends bounded JSON over standard input. It verifies the loopback peer and Host, and validates the origin and custom header for mutations. The bridge does not accept command text. Joomla core and Apache’s global configuration are outside the deployment.

