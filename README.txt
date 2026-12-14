📊 DATAVIZ INSTALLER - USER GUIDE
-----------------------------------

This installer sets up and runs the DataViz Tool – a modular Python + Streamlit app for analyzing and visualizing your data.

📦 FOLDER STRUCTURE:
-------------------
📁 dataviz-folder/
│
├── install.bat                  → Installs Python (if needed) and required packages
├── run_streamlit.bat            → Launches the app in your default web browser
├── requirements.txt             → List of Python packages needed
│
└── core/                        → Contains the main app and its modules
    ├── main_app.py              → Entry point for the app
    ├── docs.py
    ├── data_preprocessing.py
    ├── create_data.py
    ├── combine_data.py
    ├── create_rte_format.py
    └── plot_data.py

💡 How to Use:
==============

🔧 Step 1: Install the Application
----------------------------------
1. Double-click `install.bat`
2. When prompted with:
   `Proceed with installation? [y/n]`
   Type: `y` then press Enter
3. Wait for the message: “All packages installed.”

▶️ Step 2: Run the App
----------------------
1. After installation is complete, double-click `run_streamlit.bat` to launch the app
2. This will launch the app in your browser (usually at: http://localhost:8501)

📌 Notes:
----------------------
- To re-run the app later, just double-click `run_streamlit.bat`
- Make sure you're connected to the internet (Python needs to be downloaded if missing)
- If nothing happens when you double-click: Right-click the `.bat` file and choose **"Run as administrator"**

Enjoy the dataviz! ✨
