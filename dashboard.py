import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import datetime
import requests # Imported at top for safety

# --- PAGE CONFIG ---
st.set_page_config(page_title="Jensen Farm Analytics", layout="wide", page_icon="🌾")

st.title("🌾 Jensen Farm Analytics: Multi-Crop Manager")

# --- SIDEBAR CONTROLS ---
st.sidebar.header("Navigation")
mode = st.sidebar.radio("Go to:", ["Farm Dashboard", "Strategy & Optimization", "Real Estate Tools"])

st.sidebar.markdown("---")
st.sidebar.header("🏔️ Wellsville FarmCast")

# Wellsville, UT Coordinates
lat, lon = 41.639, -111.933

# --- SIDEBAR WEATHER ---
try:
    # We ask for Current (Temp, Wind, Rain) AND Daily Forecast (High/Low, Precip %)
    weather_url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&current=temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m,wind_direction_10m&daily=temperature_2m_max,temperature_2m_min,precipitation_probability_max&temperature_unit=fahrenheit&wind_speed_unit=mph&timezone=America%2FDenver"
    
    w_data = requests.get(weather_url).json()
    
    # 1. CURRENT CONDITIONS
    cur = w_data['current']
    
    # Wind Logic (Spray Guide)
    wind_speed = cur['wind_speed_10m']
    
    c1, c2 = st.sidebar.columns(2)
    c1.metric("Temp", f"{cur['temperature_2m']}°F")
    c2.metric("Wind", f"{wind_speed} mph")
    
    # Spraying Stoplight
    if wind_speed < 7:
        st.sidebar.success("✅ SPRAY: Low Wind")
    elif wind_speed < 12:
        st.sidebar.warning("⚠️ CAUTION: Breezy")
    else:
        st.sidebar.error(f"❌ STOP: High Drift Risk ({wind_speed} mph)")
        
    # 2. 3-DAY OUTLOOK
    st.sidebar.subheader("3-Day Outlook")
    daily = w_data['daily']
    
    # Loop through next 3 days
    for i in range(3):
        day_date = datetime.datetime.now() + datetime.timedelta(days=i)
        day_name = day_date.strftime("%a") # Mon, Tue, Wed
        
        max_t = daily['temperature_2m_max'][i]
        min_t = daily['temperature_2m_min'][i]
        precip = daily['precipitation_probability_max'][i]
        
        # Icon logic
        icon = "☀️"
        if precip > 20: icon = "⛅"
        if precip > 50: icon = "🌧️"
        
        st.sidebar.markdown(f"**{day_name}** {icon} {max_t:.0f}° / {min_t:.0f}°F (Rain: {precip}%)")

except Exception as e:
    st.sidebar.error("Connecting to Weather Station...")

# --- SIDEBAR SHORTCUTS ---
st.sidebar.markdown("---")
st.sidebar.header("📊 Data Shortcuts")
st.sidebar.info("Use these official reports to fill in your manual prices.")

st.sidebar.link_button("🔗 USU Utah Market Prices", "https://extension.usu.edu/apec/agribusiness-food/prices-markets")
st.sidebar.link_button("📄 USDA Utah Hay Report", "https://www.ams.usda.gov/mnreports/ams_2763.pdf")


# --- HELPER FUNCTIONS ---
def get_live_price(ticker):
    """Fetches live price, returns None if fails."""
    try:
        data = yf.download(ticker, period="5d", progress=False)['Close']
        if isinstance(data, pd.DataFrame):
            data = data.iloc[:, 0]
        return float(data.iloc[-1])
    except:
        return None

# --- MODULE 1: FARM DASHBOARD ---
if mode == "Farm Dashboard":
    st.header("🚜 Whole Farm Profitability")
    
    # -- GLOBAL SETTINGS --
    if 'acres_wheat' not in st.session_state: st.session_state.acres_wheat = 300
    if 'acres_barley' not in st.session_state: st.session_state.acres_barley = 200
    if 'acres_hay' not in st.session_state: st.session_state.acres_hay = 100

    # --- MAGIC CLIPBOARD ---
    with st.expander("📋 Magic Clipboard: Parse USDA/USU Reports", expanded=False):
        st.write("Copy text from the USDA Hay Report or USU email and paste it below.")
        raw_text = st.text_area("Paste Report Text Here:", height=150, placeholder="Example: Alfalfa... Premium... 220.00 - 240.00...")
        
        if raw_text:
            import re
            st.markdown("#### 🕵️ Detected Prices:")
            hay_match = re.search(r'(Alfalfa|Hay).*?\$?(\d{2,3}(?:\.\d{2})?)', raw_text, re.IGNORECASE)
            barley_match = re.search(r'(Barley|Grain).*?\$?(\d{1,2}(?:\.\d{2})?)', raw_text, re.IGNORECASE)
            
            c1, c2 = st.columns(2)
            
            # HAY DETECTION
            if hay_match:
                detected_hay = float(hay_match.group(2))
                c1.success(f"Found Hay Price: ${detected_hay}")
                if c1.button("Use this Hay Price"):
                    st.session_state['detected_hay_price'] = detected_hay
                    st.rerun()
            else:
                c1.info("No 'Alfalfa' price pattern found.")
                
            # BARLEY DETECTION
            if barley_match:
                detected_barley = float(barley_match.group(2))
                c2.success(f"Found Barley Price: ${detected_barley}")
                if c2.button("Use this Barley Price"):
                    st.session_state['detected_barley_price'] = detected_barley
                    st.rerun()
            else:
                c2.info("No 'Barley' price pattern found.")

    # -- TABS FOR EACH CROP --
    tab1, tab2, tab3 = st.tabs(["🍞 Wheat (Futures)", "🍺 Barley (Manual)", "🌿 Hay (Manual)"])

    # === WHEAT TAB ===
    with tab1:
        st.subheader("Wheat Management")
        c1, c2, c3 = st.columns(3)
        with c1: w_acres = st.number_input("Wheat Acres", value=st.session_state.acres_wheat, key='w_a')
        with c2: w_yield = st.number_input("Yield (Bu/Acre)", value=60, key='w_y')
        with c3: w_cost = st.number_input("Breakeven Cost ($/Bu)", value=5.15)
            
        live_wheat_cents = get_live_price("ZW=F")
        if live_wheat_cents:
            live_wheat_price = live_wheat_cents / 100
            st.success(f"🟢 Live Market Price (Chicago): ${live_wheat_price:.2f}/bu")
        else:
            live_wheat_price = st.number_input("Manual Price ($/Bu)", value=6.00)
            st.warning("Could not fetch live futures. Using manual price.")

        w_rev = w_acres * w_yield * live_wheat_price
        w_profit = w_rev - (w_acres * w_yield * w_cost)

    # === BARLEY TAB ===
    with tab2:
        st.subheader("Barley Management")
        st.info("ℹ️ Barley futures are illiquid. Please input your local elevator price.")
        c1, c2, c3 = st.columns(3)
        with c1: b_acres = st.number_input("Barley Acres", value=st.session_state.acres_barley, key='b_a')
        with c2: b_yield = st.number_input("Yield (Bu/Acre)", value=80, key='b_y')
        with c3: 
            default_barley = st.session_state.get('detected_barley_price', 5.50)
            b_price = st.number_input("Local Price ($/Bu)", value=default_barley, key='b_p')
            b_cost = st.number_input("Breakeven ($/Bu)", value=4.00, key='b_c')

        b_rev = b_acres * b_yield * b_price
        b_profit = b_rev - (b_acres * b_yield * b_cost)

    # === HAY TAB ===
    with tab3:
        st.subheader("Hay/Alfalfa Management")
        c1, c2, c3 = st.columns(3)
        with c1: h_acres = st.number_input("Hay Acres", value=st.session_state.acres_hay, key='h_a')
        with c2: h_yield = st.number_input("Yield (Tons/Acre)", value=4.0, key='h_y')
        with c3: 
            default_hay = st.session_state.get('detected_hay_price', 180.00)
            h_price = st.number_input("Market Price ($/Ton)", value=default_hay, key='h_p_2')
            h_cost = st.number_input("Breakeven ($/Ton)", value=120.00, key='h_c')

        h_rev = h_acres * h_yield * h_price
        h_profit = h_rev - (h_acres * h_yield * h_cost)

        # USU Hay Price Forecaster
        with st.expander("🔮 USU Hay Price Forecaster (Beta)", expanded=True):
            try:
                f_corn = get_live_price("ZC=F") 
                if f_corn: f_corn = f_corn / 100
                f_cattle = get_live_price("GF=F")
                f_milk = get_live_price("DC=F")
                
                if not f_corn: f_corn = 4.50
                if not f_milk: f_milk = 16.00 
                if not f_cattle: f_cattle = 240.00
                
                c1, c2, c3 = st.columns(3)
                c1.metric("🌽 Corn Futures", f"${f_corn:.2f}/bu")
                c2.metric("🐂 Cattle Futures", f"${f_cattle:.2f}/cwt")
                c3.metric("🥛 Milk Futures", f"${f_milk:.2f}/cwt")
                
                base_hay_price = st.number_input("Base Hay Price", value=180.00, key='h_base_price')
                strength_score = (f_corn * 16.49) + (f_milk * 1.80) + (f_cattle * 0.37)
                
                st.markdown(f"**Market Signal Strength:** `{strength_score:.2f}`")
                if strength_score > 150:
                    st.success("📈 Signal: STRONG UPWARD pressure on Hay Prices")
                else:
                    st.warning("📉 Signal: WEAK/NEUTRAL pressure on Hay Prices")
            except Exception as e:
                st.error(f"Could not load futures model: {e}")

    # --- TOTAL FARM SUMMARY ---
    st.markdown("---")
    st.header("📊 Farm Summary")
    
    total_acres = w_acres + b_acres + h_acres
    total_rev = w_rev + b_rev + h_rev
    total_profit = w_profit + b_profit + h_profit

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Total Acres", f"{total_acres:,.0f}")
    m2.metric("Total Revenue", f"${total_rev:,.0f}")
    m3.metric("Total Profit", f"${total_profit:,.0f}", delta_color="normal" if total_profit > 0 else "inverse")
    
    margin = (total_profit / total_rev) * 100 if total_rev > 0 else 0
    m4.metric("Profit Margin", f"{margin:.1f}%")

    if total_rev > 0:
        st.subheader("Revenue Mix")
        chart_data = pd.DataFrame({
            "Crop": ["Wheat", "Barley", "Hay"],
            "Revenue": [w_rev, b_rev, h_rev]
        })
        st.bar_chart(chart_data, x="Crop", y="Revenue")
        
        # AllHay Integration
        with tab3:
            st.markdown("---")
            st.subheader("Search Local Listings")
            with st.expander("🔎 Scan AllHay.com for Local Prices", expanded=False):
                target_url = st.text_input("Listing URL", value="https://allhay.com/listing-variety/alfalfa/")
                if st.button("Scan Market"):
                    try:
                        from bs4 import BeautifulSoup
                        import re
                        headers = {"User-Agent": "Mozilla/5.0"}
                        response = requests.get(target_url, headers=headers)
                        soup = BeautifulSoup(response.text, 'html.parser')
                        text_content = soup.get_text()
                        price_matches = re.findall(r"\$(\d+(?:\.\d+)?)\s*per\s*(Ton|Bale)", text_content, re.IGNORECASE)
                        
                        if price_matches:
                            df_prices = pd.DataFrame(price_matches, columns=["Price", "Unit"])
                            df_prices["Price"] = df_prices["Price"].astype(float)
                            df_tons = df_prices[df_prices["Unit"].str.lower() == "ton"]
                            df_bales = df_prices[df_prices["Unit"].str.lower() == "bale"]
                            
                            c1, c2 = st.columns(2)
                            with c1:
                                if not df_tons.empty:
                                    st.metric("Avg Price per Ton", f"${df_tons['Price'].mean():.2f}")
                                    st.dataframe(df_tons, height=150)
                            with c2:
                                if not df_bales.empty:
                                    st.metric("Avg Price per Bale", f"${df_bales['Price'].mean():.2f}")
                                    st.dataframe(df_bales, height=150)
                        else:
                            st.warning("Could not find patterns.")
                    except Exception as e:
                        st.error(f"Scanning failed: {e}")

# --- MODULE 2: STRATEGY ---
elif mode == "Strategy & Optimization":
    st.header("🧠 Strategic War Room")
    
    # 1. SEASONALITY
    st.subheader("📅 Seasonal Price Predictor")
    target_crop = st.selectbox("Select Commodity:", ["Wheat (ZW=F)", "Corn (ZC=F)"])
    ticker_map = {"Wheat (ZW=F)": "ZW=F", "Corn (ZC=F)": "ZC=F"}
    
    if st.button("Analyze Seasonality"):
        with st.spinner("Crunching data..."):
            try:
                df_season = yf.download(ticker_map[target_crop], period="10y", interval="1mo")['Close']
                if isinstance(df_season, pd.DataFrame): df_season = df_season.iloc[:, 0]
                df_season = df_season.to_frame(name="Price")
                df_season['Month'] = df_season.index.month
                monthly_avg = df_season.groupby('Month')['Price'].mean()
                
                st.bar_chart(monthly_avg)
            except Exception as e:
                st.error(f"Error: {e}")

    st.markdown("---")

    # 2. PORTFOLIO OPTIMIZER
    st.subheader("⚖️ Crop Portfolio Optimizer")
    c1, c2, c3 = st.columns(3)
    p_wheat = c1.slider("Wheat %", 0, 100, 50)
    p_barley = c2.slider("Barley %", 0, 100, 30)
    p_hay = c3.slider("Hay %", 0, 100, 20)
    
    # (Portfolio logic simplified for brevity - kept logic intact)
    port_return = (p_wheat/100 * 0.15) + (p_barley/100 * 0.10) + (p_hay/100 * 0.06)
    port_vol = (p_wheat/100 * 0.20) + (p_barley/100 * 0.15) + (p_hay/100 * 0.05)
    sharpe = (port_return - 0.04) / port_vol if port_vol > 0 else 0
    
    m1, m2, m3 = st.columns(3)
    m1.metric("Projected Margin", f"{port_return*100:.1f}%")
    m2.metric("Risk Level", f"{port_vol*100:.1f}%")
    m3.metric("Sharpe Ratio", f"{sharpe:.2f}")

    st.markdown("---")

    # 3. HEDGING CALCULATOR
    st.subheader("🛡️ Hedging & Exit Strategy")
    h1, h2, h3 = st.columns(3)
    strike = h2.number_input("Put Strike ($)", value=6.00)
    premium = h3.number_input("Premium Cost", value=0.30)
    st.metric("Floor Price", f"${strike - premium:.2f}")

    st.markdown("---")
    
    # 4. BIN VS BANK (COST OF CARRY)
    st.subheader("🏭 Storage Decision: Sell Now or Store?")
    c1, c2, c3 = st.columns(3)
    current_bid = c1.number_input("Current Cash Bid ($)", value=6.00)
    future_bid = c2.number_input("Target Future Price ($)", value=6.60)
    months_held = c3.number_input("Months to Store", value=6)
    
    c4, c5 = st.columns(2)
    interest_rate = c4.number_input("Operating Note Interest %", value=8.5) / 100
    storage_cost_mo = c5.number_input("Storage Cost ($/bu/mo)", value=0.05)
    
    interest_cost = (current_bid * interest_rate * (months_held/12))
    storage_total = storage_cost_mo * months_held
    total_cost = interest_cost + storage_total
    gain_loss = (future_bid - total_cost) - current_bid
    
    st.metric("Cost to Carry", f"${total_cost:.2f}")
    st.metric("Net Gain/Loss", f"${gain_loss:.2f}", delta_color="normal" if gain_loss > 0 else "inverse")

    st.markdown("---")

    # 5. REPAIR VS REPLACE
    st.subheader("🚜 Iron Upgrade: Repair vs. Replace")
    c1, c2 = st.columns(2)
    
    with c1:
        st.markdown("#### 🛠️ Option A: Keep Old")
        repair_cost = st.number_input("Annual Repairs", value=12000)
        downtime = st.number_input("Lost Time Cost", value=5000)
        total_maint = repair_cost + downtime
        
    with c2:
        st.markdown("#### ✨ Option B: Buy New")
        purchase = st.number_input("Purchase Price", value=150000)
        trade = st.number_input("Trade-In", value=40000)
        tax_rate = st.number_input("Tax Rate %", value=24) / 100
        sec179 = st.checkbox("Section 179?", value=True)

    after_tax_repair = total_maint * (1 - tax_rate)
    net_pocket = purchase - trade
    tax_savings = net_pocket * tax_rate if sec179 else net_pocket * 0.1429 * tax_rate
    real_cost_new = net_pocket - tax_savings
    
    k1, k2, k3 = st.columns(3)
    k1.metric("Cost to Keep", f"${after_tax_repair:,.0f}")
    k2.metric("Cost to Upgrade", f"${real_cost_new:,.0f}")
    
    if after_tax_repair > 0:
        breakeven = real_cost_new / after_tax_repair
        k3.metric("ROI Breakeven", f"{breakeven:.1f} Years")
st.markdown("---")

    # 6. MONTE CARLO PRICE PREDICTOR (THE CRYSTAL BALL)
    # ---------------------------------------------------------
st.subheader("🔮 Price Forecaster (Monte Carlo Simulation)")
st.info("Simulates 1,000 possible future price paths based on historical volatility.")

mc1, mc2, mc3 = st.columns(3)
mc_crop = mc1.selectbox("Select Commodity", ["Wheat (ZW=F)", "Corn (ZC=F)", "Feeder Cattle (GF=F)"])
days_to_sim = mc2.slider("Days to Forecast", 30, 180, 90)
simulations = 1000 # Number of paths to run

# Map friendly names to tickers
mc_ticker_map = {
        "Wheat (ZW=F)": "ZW=F", 
        "Corn (ZC=F)": "ZC=F",
        "Feeder Cattle (GF=F)": "GF=F"
    }
    
if st.button("Run Simulation 🎲"):
        with st.spinner(f"Simulating {simulations} outcomes..."):
            try:
                # 1. Get History
                ticker = mc_ticker_map[mc_crop]
                # We need 1 year of data to get accurate volatility
                hist = yf.download(ticker, period="1y", progress=False)['Close']
                
                # Clean Data
                if isinstance(hist, pd.DataFrame): hist = hist.iloc[:, 0]
                
                # 2. Calculate Stats
                last_price = float(hist.iloc[-1])
                log_returns = np.log(1 + hist.pct_change())
                u = log_returns.mean()
                var = log_returns.var()
                drift = u - (0.5 * var)
                stdev = log_returns.std()
                
                # 3. The Monte Carlo Math
                # Formula: Price_today * e^(drift + stdev * Random_Z)
                # We create a matrix: [Days x Simulations]
                daily_returns = np.exp(drift + stdev * np.random.normal(0, 1, (days_to_sim, simulations)))
                
                price_paths = np.zeros_like(daily_returns)
                price_paths[0] = last_price
                
                for t in range(1, days_to_sim):
                    price_paths[t] = price_paths[t-1] * daily_returns[t]
                
                # 4. Visualize
                st.line_chart(price_paths[:, :50]) # Show just 50 "spaghetti" lines to keep it clean
                
                # 5. Analysis (The "Cone")
                final_prices = price_paths[-1]
                p95 = np.percentile(final_prices, 95) # Best Case (Top 5%)
                p50 = np.percentile(final_prices, 50) # Median
                p05 = np.percentile(final_prices, 5)  # Worst Case (Bottom 5%)
                
                k1, k2, k3 = st.columns(3)
                k1.metric("Bear Case (Bottom 5%)", f"${p05:.2f}")
                k2.metric("Most Likely (Median)", f"${p50:.2f}")
                k3.metric("Bull Case (Top 5%)", f"${p95:.2f}")
                
                st.caption(f"Based on current volatility, there is a 90% chance the price will land between ${p05:.2f} and ${p95:.2f} in {days_to_sim} days.")
                
            except Exception as e:
                st.error(f"Simulation failed: {e}")
# --- MODULE 3: REAL ESTATE ---
elif mode == "Real Estate Tools":
    st.header("🏠 Real Estate Strategy")
    st.write("Evaluate land deals and calculate fair rental rates.")

    tab1, tab2 = st.tabs(["📝 Fair Cash Rent Calc", "⚖️ Buy vs. Lease (Coming Soon)"])

    # 1. FAIR CASH RENT CALCULATOR
    with tab1:
        st.subheader("💰 Fair Cash Rent Calculator")
        st.info("Don't just guess. Calculate the maximum rent you can pay while still making a profit.")

        # Step 1: Revenue Inputs
        st.markdown("#### 1. Revenue Potential")
        col1, col2, col3 = st.columns(3)
        with col1:
            crop_type = st.selectbox("Crop", ["Alfalfa/Hay", "Corn", "Wheat", "Barley"])
        with col2:
            r_yield = st.number_input("Expected Yield (Per Acre)", value=5.0, help="Tons for Hay, Bu for Grain")
        with col3:
            r_price = st.number_input("Expected Price ($)", value=180.00, help="Per Ton or Bushel")

        gross_revenue = r_yield * r_price
        st.metric("Gross Revenue per Acre", f"${gross_revenue:,.2f}")

        # Step 2: Cost Inputs
        st.markdown("#### 2. Your Costs (Per Acre)")
        st.caption("Enter your operating costs (Seed, Fertilizer, Chemical, Fuel, Labor). Do NOT include rent here.")
        
        c1, c2, c3 = st.columns(3)
        with c1:
            variable_costs = st.number_input("Operating Expenses ($/acre)", value=350.00, 
                                           help="Total cost to grow the crop, excluding rent.")
        with c2:
            overhead = st.number_input("Overhead/Machinery ($/acre)", value=50.00,
                                     help="Insurance, depreciation, shop costs.")
        with c3:
            # Crucial: Farmer needs to get paid first!
            mgmt_fee = st.number_input("Your Profit Goal ($/acre)", value=100.00, 
                                     help="The profit YOU need to make to justify the work.")

        total_farmer_cost = variable_costs + overhead + mgmt_fee

        # Step 3: The Calculation
        st.markdown("---")
        st.subheader("Results: What can you afford?")

        # Method A: Tenant's Residual (The "Safe" Number)
        max_rent_ability = gross_revenue - total_farmer_cost
        
        # Method B: Share of Crop (The "Napkin" Number)
        # Traditionally, landlords get ~25-35% of gross revenue for Hay/Grain
        share_rent_low = gross_revenue * 0.25
        share_rent_high = gross_revenue * 0.35

        # Display
        r1, r2 = st.columns(2)
        
        with r1:
            st.markdown("##### 🛡️ The 'Safe' Max Rent")
            st.metric("Max Rent (Tenant's Residual)", f"${max_rent_ability:.2f}", 
                     delta="Your Profit Protected", delta_color="normal")
            st.caption(f"If you pay this amount, you cover all costs AND make your ${mgmt_fee} profit.")

        with r2:
            st.markdown("##### 🤝 Market Standard Range")
            st.metric("25% - 35% Share Equivalent", f"${share_rent_low:.0f} - ${share_rent_high:.0f}")
            st.caption("This is what a landlord typically expects based on a crop-share agreement.")

        # Visualizing the Pie
        st.write("#### 🍰 Where the Money Goes (at Max Rent)")
        
        # Data for chart
        rent_to_graph = max(0, max_rent_ability) # Prevent negative bars
        
        df_rent = pd.DataFrame({
            "Category": ["Operating Costs", "Your Profit", "Rent to Landlord"],
            "Amount": [variable_costs + overhead, mgmt_fee, rent_to_graph]
        })
        
        # FIX: Pivot the data so each Category is a Column. 
        # This allows us to assign a unique color to each column.
        df_chart = df_rent.set_index("Category").T
        
        st.bar_chart(
            df_chart, 
            color=["#FF4B4B", "#00CC96", "#FFA15A"] # Red, Green, Orange
        )
        
        # Advice Logic
        if max_rent_ability < share_rent_low:
            st.error("⚠️ WARNING: Your costs are too high to pay market rent. Negotiate lower or improve efficiency.")
        elif max_rent_ability > share_rent_high:
            st.success("✅ GREEN LIGHT: You can afford market rent and still make a solid bonus profit.")
        else:
            st.warning("⚖️ NEGOTIATION ZONE: You can afford market rent, but it will be tight.")

    with tab2:
        st.subheader("⚖️ Buy vs. Lease Analysis")
        st.info("Coming soon: Compare buying land vs. renting it over 20 years.")
with tab2:
        st.subheader("⚖️ Buy vs. Lease Analyzer (20-Year Horizon)")
        st.write("Should you buy the neighbor's field or just rent it? This tool compares the long-term wealth effect.")

        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("#### 🚜 The Land Deal")
            acres = st.number_input("Acres to Acquire", value=40)
            price_per_acre = st.number_input("Purchase Price ($/acre)", value=12000)
            rent_per_acre = st.number_input("Annual Rent Cost if Leased ($/acre)", value=250)
            
            st.markdown("#### 📈 Growth Assumptions")
            land_appreciation = st.slider("Land Value Increase (%/yr)", 1.0, 10.0, 4.0, 
                                        help="Historical avg is ~4-5%")
            rent_inflation = st.slider("Rent Increase (%/yr)", 0.0, 10.0, 2.0)

        with col2:
            st.markdown("#### 🏦 Loan & Opportunity")
            down_payment_pct = st.slider("Down Payment %", 0, 100, 20)
            interest_rate = st.number_input("Loan Interest Rate (%)", value=7.5) / 100
            loan_term = st.selectbox("Loan Term (Years)", [15, 20, 30], index=1)
            
            market_return = st.number_input("Alternative Investment Return (%)", value=5.0, 
                                          help="If you didn't buy land, what % could this money earn in the market/savings?") / 100

        # --- THE MATH ---
        years = 20
        total_price = acres * price_per_acre
        down_payment = total_price * (down_payment_pct / 100)
        loan_amount = total_price - down_payment
        
        # Mortgage Calc (PMT)
        if interest_rate > 0:
            monthly_rate = interest_rate / 12
            n_payments = loan_term * 12
            monthly_payment = loan_amount * (monthly_rate * (1 + monthly_rate)**n_payments) / ((1 + monthly_rate)**n_payments - 1)
            annual_debt_service = monthly_payment * 12
        else:
            annual_debt_service = loan_amount / loan_term

        # SIMULATION
        buy_equity = down_payment
        buy_wealth = []
        lease_wealth = []
        
        # Lease Scenario: We start with the Down Payment cash in the bank
        lease_savings = down_payment 
        
        current_rent = rent_per_acre * acres
        current_land_value = total_price
        remaining_loan = loan_amount
        
        for i in range(1, years + 1):
            # --- SCENARIO A: BUY ---
            # 1. Land goes up
            current_land_value *= (1 + land_appreciation/100)
            
            # 2. Pay down loan (simplified principal reduction)
            # Interest for this year
            interest_payment = remaining_loan * interest_rate
            principal_payment = annual_debt_service - interest_payment
            remaining_loan -= principal_payment
            if remaining_loan < 0: remaining_loan = 0
            
            # Net Wealth = Asset Value - Debt
            wealth_buy = current_land_value - remaining_loan
            buy_wealth.append(wealth_buy)
            
            # --- SCENARIO B: LEASE ---
            # You pay rent, but you DON'T pay mortgage/taxes.
            # The "Cash Flow Difference" (Mortgage - Rent) is invested or lost.
            
            cost_to_own = annual_debt_service + (current_land_value * 0.005) # 0.5% Prop Tax estimate
            cost_to_rent = current_rent
            
            # If owning costs MORE than renting, the Renter saves that difference and invests it.
            # If owning costs LESS, the Renter "loses" that opportunity cost relative to the Buyer.
            cash_difference = cost_to_own - cost_to_rent
            
            # Grow the savings
            lease_savings *= (1 + market_return)
            # Add the yearly savings (or subtract the loss)
            lease_savings += cash_difference
            
            lease_wealth.append(lease_savings)
            
            # Inflate rent for next year
            current_rent *= (1 + rent_inflation/100)

        # RESULTS
        st.markdown("---")
        st.subheader(f"Results after {years} Years")
        
        final_buy = buy_wealth[-1]
        final_lease = lease_wealth[-1]
        delta = final_buy - final_lease
        
        m1, m2, m3 = st.columns(3)
        m1.metric("Wealth if you BUY", f"${final_buy:,.0f}", help="Land Value - Remaining Debt")
        m2.metric("Wealth if you LEASE", f"${final_lease:,.0f}", help="Invested Savings over 20 years")
        m3.metric("Net Advantage", f"${delta:,.0f}", 
                 delta="Buying Wins" if delta > 0 else "Leasing Wins",
                 delta_color="normal")
        
        # CHART
        chart_data = pd.DataFrame({
            "Year": range(1, years + 1),
            "Buying Wealth": buy_wealth,
            "Leasing Portfolio": lease_wealth
        }).set_index("Year")
        
        st.line_chart(chart_data, color=["#00CC96", "#EF553B"])
        
        if delta > 0:
            st.success("🏆 **VERDICT: BUY THE LAND.** The appreciation of the dirt outweighs the cost of the loan.")
        else:
            st.warning("📉 **VERDICT: KEEP RENTING.** You make more money investing your cash elsewhere than sinking it into this field.")
