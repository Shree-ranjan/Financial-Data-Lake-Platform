# 📊 Grafana Integration Guide for Financial Data Lake Platform

## 🎯 Accessing Grafana

**Grafana URL**: http://localhost:3000
**Default Credentials**: 
- Username: `admin`
- Password: `admin123`

## 🚀 First Time Login

1. Open your browser and go to http://localhost:3000
2. Login with:
   - Username: `admin`
   - Password: `admin123`
3. You'll be prompted to change the password - you can skip this for now

## 🛠️ Setting Up Your First Dashboard

### Step 1: Add Data Source

1. Click on the gear icon ⚙️ in the left sidebar (Configuration)
2. Select "Data Sources"
3. Click "Add data source"
4. Select "PostgreSQL" (since that's what we're using)
5. Configure the data source:
   - **Name**: Financial Data Lake
   - **Host**: postgres:5432 (internal Docker network)
   - **Database**: financial_data_lake
   - **User**: postgres
   - **Password**: postgres123
   - **SSL Mode**: disable
6. Click "Save & Test" - you should see "Database Connection OK"

### Step 2: Create Your First Dashboard

1. Click the "+" icon in the left sidebar
2. Select "Create Dashboard"
3. Click "Add new panel"
4. In the query editor:
   - Select your data source ("Financial Data Lake")
   - Switch to "Builder" mode if needed
   - You can write queries like:
     ```sql
     SELECT now() as time, 100 as value
     ```
5. Click "Apply" to save the panel

### Step 3: Import Pre-built Dashboards

1. Click the "+" icon in the left sidebar
2. Select "Import"
3. Enter dashboard ID: `1860` (Node Exporter Full for system metrics)
4. Click "Load"
5. Select your data source
6. Click "Import"

## 📈 Financial Data Dashboard Examples

### Example 1: Stock Price Dashboard

Create a dashboard with these panels:

1. **Current Stock Prices**
   - Query: Simple table showing latest prices
   - Visualization: Table

2. **Price Trends**
   - Query: Time series of stock prices
   - Visualization: Graph

3. **Volume Analysis**
   - Query: Trading volume over time
   - Visualization: Bar chart

### Example 2: System Performance Dashboard

1. **CPU Usage**
2. **Memory Usage**
3. **Disk I/O**
4. **Network Traffic**

## 🔧 Useful Grafana Tips

### Navigation
- Left sidebar contains main navigation
- Top bar has quick actions and user menu
- Dashboards can be organized in folders

### Panel Types
- **Graph**: Time series data
- **Table**: Tabular data
- **Stat**: Single value display
- **Gauge**: Circular progress indicator
- **Bar Gauge**: Horizontal progress bar
- **Heatmap**: Density visualization

### Variables
- Use variables for dynamic dashboards
- Define in dashboard settings
- Reference with `$variable_name`

## 🎨 Making Your Dashboards Beautiful

### Themes
1. Click user profile (bottom left)
2. Select "Preferences"
3. Choose a theme (Light/Dark)

### Panel Organization
- Drag panels to resize
- Use rows to group related panels
- Set panel titles for clarity

### Annotations
- Add contextual information to graphs
- Useful for marking events or incidents

## 🚀 Advanced Features

### Alerting
1. Create alert rules in panels
2. Define thresholds
3. Set up notification channels (email, Slack, etc.)

### Sharing
- Export dashboards as JSON
- Share direct links
- Embed in other applications

## 📚 Learning Resources

### Official Documentation
- [Grafana Docs](https://grafana.com/docs/)
- [Grafana Tutorials](https://grafana.com/tutorials/)

### Community
- [Grafana Community](https://community.grafana.com/)
- [Grafana Blog](https://grafana.com/blog/)

## 🎯 Quick Wins for Your Portfolio

1. **Create a "Financial Data Overview" dashboard**
   - Show system health metrics
   - Display data ingestion rates
   - Monitor API response times

2. **Build a "Data Lake Metrics" dashboard**
   - Storage usage by zone
   - Data freshness indicators
   - Processing pipeline status

3. **Design a "Business KPIs" dashboard**
   - Number of records processed
   - Data quality metrics
   - System performance indicators

## 🛡️ Security Best Practices

- Change default passwords
- Use role-based access control
- Enable authentication
- Regular security updates

---

**🎉 You now have a complete monitoring solution with Grafana for your financial data lake platform!**