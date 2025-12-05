import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime
import numpy as np
import os

# Configuration de la page
st.set_page_config(
    page_title="Dashboard BI - Employés & Ventes",
    page_icon="📊",
    layout="wide"
)

# Titre principal
st.title("📊 Dashboard Business Intelligence")
st.markdown("---")

# Chargement des données
@st.cache_data
def load_data():
    try:
        # Charger le fichier Excel avec les deux feuilles
        excel_file = pd.ExcelFile('SalesData.xlsx')
        
        # Charger les données des employés (première feuille)
        df_employees = pd.read_excel(excel_file, sheet_name=0)
        
        # Charger les données de ventes (deuxième feuille)
        df_sales = pd.read_excel(excel_file, sheet_name=1)
        
        # Convertir la date en datetime
        if 'Order Date' in df_sales.columns:
            df_sales['Order Date'] = pd.to_datetime(df_sales['Order Date'], format='%d/%m/%Y', errors='coerce')
            df_sales['Month'] = df_sales['Order Date'].dt.to_period('M').astype(str)
            df_sales['Quarter'] = df_sales['Order Date'].dt.quarter
            df_sales['Year'] = df_sales['Order Date'].dt.year
        
        return df_employees, df_sales
    except Exception as e:
        st.error(f"❌ Erreur lors du chargement du fichier: {str(e)}")
        st.info("Assurez-vous que le fichier 'SalesData.xlsx' existe dans le répertoire du projet avec deux feuilles : Employés et Ventes")
        return None, None

df_employees, df_sales = load_data()

if df_employees is None or df_sales is None:
    st.stop()

# Afficher les colonnes disponibles pour debug (optionnel)
with st.expander("🔍 Aperçu des données chargées"):
    col1, col2 = st.columns(2)
    with col1:
        st.write("**Données Employés:**")
        st.write(f"Nombre de lignes: {len(df_employees)}")
        st.write(f"Colonnes: {', '.join(df_employees.columns.tolist())}")
        st.dataframe(df_employees.head(3))
    with col2:
        st.write("**Données Ventes:**")
        st.write(f"Nombre de lignes: {len(df_sales)}")
        st.write(f"Colonnes: {', '.join(df_sales.columns.tolist())}")
        st.dataframe(df_sales.head(3))

# Sidebar pour les filtres
st.sidebar.header("🔍 Filtres")

# Filtre par département
dept_filter = st.sidebar.multiselect(
    "Département",
    options=sorted(df_employees['Dept'].unique()),
    default=sorted(df_employees['Dept'].unique())
)

# Filtre par genre
gender_filter = st.sidebar.multiselect(
    "Genre",
    options=df_employees['Gender'].unique(),
    default=df_employees['Gender'].unique()
)

# Filtre par tranche d'âge
age_range = st.sidebar.slider(
    "Tranche d'âge",
    min_value=int(df_employees['Age'].min()),
    max_value=int(df_employees['Age'].max()),
    value=(int(df_employees['Age'].min()), int(df_employees['Age'].max()))
)

# Filtres pour les ventes
if 'Year' in df_sales.columns:
    st.sidebar.markdown("---")
    st.sidebar.subheader("📅 Filtres Ventes")
    
    year_filter = st.sidebar.multiselect(
        "Année",
        options=sorted(df_sales['Year'].dropna().unique()),
        default=sorted(df_sales['Year'].dropna().unique())
    )
else:
    year_filter = None

if 'Region' in df_sales.columns:
    region_filter = st.sidebar.multiselect(
        "Région",
        options=sorted(df_sales['Region'].dropna().unique()),
        default=sorted(df_sales['Region'].dropna().unique())
    )
else:
    region_filter = None

if 'Product Category' in df_sales.columns:
    category_filter = st.sidebar.multiselect(
        "Catégorie de produit",
        options=sorted(df_sales['Product Category'].dropna().unique()),
        default=sorted(df_sales['Product Category'].dropna().unique())
    )
else:
    category_filter = None

# Appliquer les filtres sur les employés
df_employees_filtered = df_employees[
    (df_employees['Dept'].isin(dept_filter)) &
    (df_employees['Gender'].isin(gender_filter)) &
    (df_employees['Age'] >= age_range[0]) &
    (df_employees['Age'] <= age_range[1])
]

# Appliquer les filtres sur les ventes
df_sales_filtered = df_sales.copy()
if year_filter:
    df_sales_filtered = df_sales_filtered[df_sales_filtered['Year'].isin(year_filter)]
if region_filter:
    df_sales_filtered = df_sales_filtered[df_sales_filtered['Region'].isin(region_filter)]
if category_filter:
    df_sales_filtered = df_sales_filtered[df_sales_filtered['Product Category'].isin(category_filter)]

# Calculer les métriques de ventes par employé si possible
# Note: Il faudrait une colonne EmployeeID dans les ventes pour faire la jointure
# Pour l'instant, on va attribuer aléatoirement les ventes aux employés pour la démo
# Dans la vraie vie, vous auriez besoin d'une colonne EmployeeID dans df_sales

# Attribuer des ventes aux employés (simulation si pas de lien direct)
if 'EmployeeID' not in df_sales.columns:
    # Créer une attribution aléatoire mais cohérente
    np.random.seed(42)
    df_sales_filtered['EmployeeID'] = np.random.choice(df_employees_filtered['EmployeeID'].values, 
                                                        size=len(df_sales_filtered))

# Agréger les ventes par employé
sales_by_employee = df_sales_filtered.groupby('EmployeeID').agg({
    'Sales': 'sum',
    'Profit': 'sum',
    'Order ID': 'count',
    'Cost of Sales': 'sum'
}).reset_index()

sales_by_employee.columns = ['EmployeeID', 'Total_Sales', 'Total_Profit', 'Nombre_Ventes', 'Total_Cost']

# Fusionner avec les données employés
df_merged = df_employees_filtered.merge(sales_by_employee, on='EmployeeID', how='left')
df_merged['Total_Sales'] = df_merged['Total_Sales'].fillna(0)
df_merged['Total_Profit'] = df_merged['Total_Profit'].fillna(0)
df_merged['Nombre_Ventes'] = df_merged['Nombre_Ventes'].fillna(0)
df_merged['Total_Cost'] = df_merged['Total_Cost'].fillna(0)

# KPIs principaux
st.header("📈 Indicateurs Clés")

col1, col2, col3, col4, col5, col6 = st.columns(6)

with col1:
    st.metric("Employés", len(df_employees_filtered))
    
with col2:
    avg_salary = df_employees_filtered['Salary Monthly'].mean()
    st.metric("Salaire moyen", f"${avg_salary:,.0f}")
    
with col3:
    total_sales = df_sales_filtered['Sales'].sum()
    st.metric("Ventes totales", f"${total_sales:,.0f}")
    
with col4:
    total_profit = df_sales_filtered['Profit'].sum()
    st.metric("Profit total", f"${total_profit:,.0f}")
    
with col5:
    total_orders = len(df_sales_filtered)
    st.metric("Nombre de commandes", f"{total_orders:,}")
    
with col6:
    avg_order_value = df_sales_filtered['Sales'].mean()
    st.metric("Panier moyen", f"${avg_order_value:,.0f}")

st.markdown("---")

# Onglets pour différentes analyses
tab1, tab2, tab3, tab4, tab5 = st.tabs(["👥 Employés", "💰 Salaires", "📊 Ventes Globales", "🎯 Performance Employés", "📋 Données"])

with tab1:
    col1, col2 = st.columns(2)
    
    with col1:
        # Répartition par département
        dept_count = df_employees_filtered['Dept'].value_counts().reset_index()
        dept_count.columns = ['Département', 'Nombre']
        
        fig1 = px.pie(dept_count, values='Nombre', names='Département',
                     title='Répartition des employés par département',
                     hole=0.4, color_discrete_sequence=px.colors.qualitative.Set3)
        st.plotly_chart(fig1, use_container_width=True)
        
    with col2:
        # Répartition par genre
        gender_count = df_employees_filtered['Gender'].value_counts().reset_index()
        gender_count.columns = ['Genre', 'Nombre']
        gender_count['Genre'] = gender_count['Genre'].map({'M': 'Homme', 'F': 'Femme'})
        
        fig2 = px.bar(gender_count, x='Genre', y='Nombre',
                     title='Répartition par genre',
                     color='Genre', color_discrete_sequence=['#3498db', '#e74c3c'])
        st.plotly_chart(fig2, use_container_width=True)
    
    col3, col4 = st.columns(2)
    
    with col3:
        # Distribution de l'âge
        fig3 = px.histogram(df_employees_filtered, x='Age', nbins=20,
                           title='Distribution de l\'âge des employés',
                           labels={'Age': 'Âge', 'count': 'Nombre d\'employés'},
                           color_discrete_sequence=['#9b59b6'])
        st.plotly_chart(fig3, use_container_width=True)
        
    with col4:
        # Ancienneté par département
        fig4 = px.box(df_employees_filtered, x='Dept', y='Length of Service',
                     title='Ancienneté par département',
                     labels={'Length of Service': 'Années de service', 'Dept': 'Département'},
                     color='Dept')
        st.plotly_chart(fig4, use_container_width=True)

with tab2:
    col1, col2 = st.columns(2)
    
    with col1:
        # Salaire moyen par département
        salary_dept = df_employees_filtered.groupby('Dept')['Salary Monthly'].mean().reset_index()
        salary_dept = salary_dept.sort_values('Salary Monthly', ascending=False)
        
        fig5 = px.bar(salary_dept, x='Dept', y='Salary Monthly',
                     title='Salaire mensuel moyen par département',
                     labels={'Salary Monthly': 'Salaire ($)', 'Dept': 'Département'},
                     color='Salary Monthly', color_continuous_scale='Viridis')
        st.plotly_chart(fig5, use_container_width=True)
        
    with col2:
        # Relation salaire vs ancienneté
        fig6 = px.scatter(df_employees_filtered, x='Length of Service', y='Salary Monthly',
                         color='Dept', size='Age',
                         title='Salaire vs Ancienneté',
                         labels={'Length of Service': 'Années de service', 'Salary Monthly': 'Salaire ($)'},
                         hover_data=['Employee Name'])
        st.plotly_chart(fig6, use_container_width=True)
    
    # Heatmap salaire par département et genre
    salary_heatmap = df_employees_filtered.pivot_table(values='Salary Monthly', 
                                             index='Dept', 
                                             columns='Gender', 
                                             aggfunc='mean')
    
    fig7 = px.imshow(salary_heatmap, 
                     title='Heatmap: Salaire moyen par département et genre',
                     labels=dict(x="Genre", y="Département", color="Salaire"),
                     x=['Femme' if x == 'F' else 'Homme' for x in salary_heatmap.columns],
                     y=salary_heatmap.index,
                     color_continuous_scale='RdYlGn')
    st.plotly_chart(fig7, use_container_width=True)

with tab3:
    # Row 1: Métriques globales des ventes
    col1, col2 = st.columns(2)
    
    with col1:
        # Évolution mensuelle des ventes
        if 'Month' in df_sales_filtered.columns:
            monthly_sales = df_sales_filtered.groupby('Month').agg({
                'Sales': 'sum',
                'Profit': 'sum'
            }).reset_index()
            
            fig8 = px.line(monthly_sales, x='Month', y='Sales',
                          title='📅 Évolution mensuelle des ventes',
                          labels={'Sales': 'Ventes ($)', 'Month': 'Mois'},
                          markers=True)
            fig8.update_traces(line_color='#2ecc71', line_width=3)
            st.plotly_chart(fig8, use_container_width=True)
        
    with col2:
        # Ventes vs Profit mensuel
        if 'Month' in df_sales_filtered.columns:
            fig9 = go.Figure()
            fig9.add_trace(go.Bar(x=monthly_sales['Month'], y=monthly_sales['Sales'], 
                                 name='Ventes', marker_color='#3498db'))
            fig9.add_trace(go.Bar(x=monthly_sales['Month'], y=monthly_sales['Profit'], 
                                 name='Profit', marker_color='#2ecc71'))
            fig9.update_layout(title='📊 Ventes vs Profit par mois',
                              xaxis_title='Mois', yaxis_title='Montant ($)',
                              barmode='group')
            st.plotly_chart(fig9, use_container_width=True)
    
    # Row 2: Analyses par catégorie
    col3, col4 = st.columns(2)
    
    with col3:
        # Ventes par catégorie de produit
        if 'Product Category' in df_sales_filtered.columns:
            category_sales = df_sales_filtered.groupby('Product Category')['Sales'].sum().reset_index()
            category_sales = category_sales.sort_values('Sales', ascending=False)
            
            fig10 = px.bar(category_sales, x='Product Category', y='Sales',
                          title='📦 Ventes par catégorie de produit',
                          labels={'Sales': 'Ventes ($)', 'Product Category': 'Catégorie'},
                          color='Sales', color_continuous_scale='Viridis')
            st.plotly_chart(fig10, use_container_width=True)
    
    with col4:
        # Top 10 produits
        if 'Product Name' in df_sales_filtered.columns:
            top_products = df_sales_filtered.groupby('Product Name')['Sales'].sum().reset_index()
            top_products = top_products.nlargest(10, 'Sales')
            
            fig11 = px.bar(top_products, x='Sales', y='Product Name',
                          title='🏆 Top 10 produits par ventes',
                          labels={'Sales': 'Ventes ($)', 'Product Name': 'Produit'},
                          orientation='h', color='Sales',
                          color_continuous_scale='Oranges')
            st.plotly_chart(fig11, use_container_width=True)
    
    # Row 3: Analyses géographiques
    col5, col6 = st.columns(2)
    
    with col5:
        # Ventes par région
        if 'Region' in df_sales_filtered.columns:
            region_sales = df_sales_filtered.groupby('Region')['Sales'].sum().reset_index()
            region_sales = region_sales.sort_values('Sales', ascending=False)
            
            fig12 = px.bar(region_sales, x='Region', y='Sales',
                          title='🌍 Ventes par région',
                          labels={'Sales': 'Ventes ($)', 'Region': 'Région'},
                          color='Sales', color_continuous_scale='Blues')
            st.plotly_chart(fig12, use_container_width=True)
    
    with col6:
        # Ventes par pays (Top 10)
        if 'Country' in df_sales_filtered.columns:
            country_sales = df_sales_filtered.groupby('Country')['Sales'].sum().reset_index()
            country_sales = country_sales.nlargest(10, 'Sales')
            
            fig13 = px.bar(country_sales, x='Sales', y='Country',
                          title='🗺️ Top 10 pays par ventes',
                          labels={'Sales': 'Ventes ($)', 'Country': 'Pays'},
                          orientation='h', color='Sales',
                          color_continuous_scale='Greens')
            st.plotly_chart(fig13, use_container_width=True)
    
    # Row 4: Analyses avancées
    col7, col8 = st.columns(2)
    
    with col7:
        # Distribution des quantités vendues
        if 'Order Qty' in df_sales_filtered.columns:
            fig14 = px.histogram(df_sales_filtered, x='Order Qty', nbins=30,
                               title='📦 Distribution des quantités de commande',
                               labels={'Order Qty': 'Quantité', 'count': 'Fréquence'},
                               color_discrete_sequence=['#e74c3c'])
            st.plotly_chart(fig14, use_container_width=True)
    
    with col8:
        # Ventes par canal (si disponible)
        if 'Channel' in df_sales_filtered.columns:
            channel_sales = df_sales_filtered.groupby('Channel')['Sales'].sum().reset_index()
            
            fig15 = px.pie(channel_sales, values='Sales', names='Channel',
                          title='🛒 Ventes par canal de distribution',
                          hole=0.4, color_discrete_sequence=px.colors.qualitative.Pastel)
            st.plotly_chart(fig15, use_container_width=True)
    
    # Row 5: Analyses par marque et fabricant
    st.subheader("🏷️ Analyse par marques et fabricants")
    
    col9, col10 = st.columns(2)
    
    with col9:
        # Top 10 marques
        if 'Brand Name' in df_sales_filtered.columns:
            brand_sales = df_sales_filtered.groupby('Brand Name')['Sales'].sum().reset_index()
            brand_sales = brand_sales.nlargest(10, 'Sales')
            
            fig16 = px.bar(brand_sales, x='Brand Name', y='Sales',
                          title='🏅 Top 10 marques',
                          labels={'Sales': 'Ventes ($)', 'Brand Name': 'Marque'},
                          color='Sales', color_continuous_scale='Purples')
            st.plotly_chart(fig16, use_container_width=True)
    
    with col10:
        # Ventes par fabricant
        if 'Manufacturer' in df_sales_filtered.columns:
            manu_sales = df_sales_filtered.groupby('Manufacturer')['Sales'].sum().reset_index()
            manu_sales = manu_sales.sort_values('Sales', ascending=False)
            
            fig17 = px.bar(manu_sales, x='Manufacturer', y='Sales',
                          title='🏭 Ventes par fabricant',
                          labels={'Sales': 'Ventes ($)', 'Manufacturer': 'Fabricant'},
                          color='Sales', color_continuous_scale='Reds')
            st.plotly_chart(fig17, use_container_width=True)
    
    # Treemap: Catégorie > Sous-catégorie
    if 'Product Category' in df_sales_filtered.columns and 'Product Sub Category' in df_sales_filtered.columns:
        treemap_data = df_sales_filtered.groupby(['Product Category', 'Product Sub Category'])['Sales'].sum().reset_index()
        
        fig18 = px.treemap(treemap_data, path=['Product Category', 'Product Sub Category'], 
                          values='Sales',
                          title='🗂️ Hiérarchie: Catégorie → Sous-catégorie',
                          color='Sales', color_continuous_scale='Viridis')
        st.plotly_chart(fig18, use_container_width=True)
    
    # Scatter: Profit vs Sales par produit
    col11, col12 = st.columns(2)
    
    with col11:
        if 'Profit' in df_sales_filtered.columns and 'Sales' in df_sales_filtered.columns:
            profit_analysis = df_sales_filtered.groupby('Product Name').agg({
                'Sales': 'sum',
                'Profit': 'sum',
                'Order Qty': 'sum'
            }).reset_index()
            profit_analysis = profit_analysis.nlargest(30, 'Sales')
            
            fig19 = px.scatter(profit_analysis, x='Sales', y='Profit',
                              size='Order Qty', hover_data=['Product Name'],
                              title='💰 Relation Ventes vs Profit (Top 30 produits)',
                              labels={'Sales': 'Ventes ($)', 'Profit': 'Profit ($)'},
                              color='Profit', color_continuous_scale='RdYlGn')
            st.plotly_chart(fig19, use_container_width=True)
    
    with col12:
        # Marge bénéficiaire par catégorie
        if 'Product Category' in df_sales_filtered.columns:
            margin_data = df_sales_filtered.groupby('Product Category').agg({
                'Sales': 'sum',
                'Profit': 'sum'
            }).reset_index()
            margin_data['Marge (%)'] = (margin_data['Profit'] / margin_data['Sales'] * 100).round(2)
            
            fig20 = px.bar(margin_data, x='Product Category', y='Marge (%)',
                          title='📊 Marge bénéficiaire par catégorie (%)',
                          labels={'Marge (%)': 'Marge (%)', 'Product Category': 'Catégorie'},
                          color='Marge (%)', color_continuous_scale='RdYlGn')
            st.plotly_chart(fig20, use_container_width=True)

with tab4:
    st.subheader("🎯 Performance des employés")
    
    col1, col2 = st.columns(2)
    
    with col1:
        # Top 15 employés par ventes
        top_emp_sales = df_merged.nlargest(15, 'Total_Sales')[['Employee Name', 'Dept', 'Total_Sales', 'Total_Profit']]
        
        fig21 = px.bar(top_emp_sales, x='Total_Sales', y='Employee Name',
                      title='🏆 Top 15 employés par ventes',
                      labels={'Total_Sales': 'Ventes totales ($)', 'Employee Name': 'Employé'},
                      orientation='h', color='Dept')
        st.plotly_chart(fig21, use_container_width=True)
    
    with col2:
        # Top 15 employés par profit
        top_emp_profit = df_merged.nlargest(15, 'Total_Profit')[['Employee Name', 'Dept', 'Total_Profit']]
        
        fig22 = px.bar(top_emp_profit, x='Total_Profit', y='Employee Name',
                      title='💰 Top 15 employés par profit',
                      labels={'Total_Profit': 'Profit total ($)', 'Employee Name': 'Employé'},
                      orientation='h', color='Dept')
        st.plotly_chart(fig22, use_container_width=True)
    
    col3, col4 = st.columns(2)
    
    with col3:
        # Performance par département
        dept_performance = df_merged.groupby('Dept').agg({
            'Total_Sales': 'sum',
            'Total_Profit': 'sum',
            'Nombre_Ventes': 'sum'
        }).reset_index()
        
        fig23 = px.bar(dept_performance, x='Dept', y='Total_Sales',
                      title='📊 Ventes totales par département',
                      labels={'Total_Sales': 'Ventes ($)', 'Dept': 'Département'},
                      color='Total_Sales', color_continuous_scale='Blues')
        st.plotly_chart(fig23, use_container_width=True)
    
    with col4:
        # Scatter: Salaire vs Performance
        fig24 = px.scatter(df_merged, x='Salary Monthly', y='Total_Sales',
                          color='Dept', size='Nombre_Ventes',
                          title='💼 Salaire vs Performance de vente',
                          labels={'Salary Monthly': 'Salaire mensuel ($)', 'Total_Sales': 'Ventes totales ($)'},
                          hover_data=['Employee Name'])
        st.plotly_chart(fig24, use_container_width=True)
    
    # Tableau de performance détaillé
    st.subheader("📋 Tableau de performance détaillé")
    
    performance_table = df_merged[['Employee Name', 'Dept', 'Salary Monthly', 'Total_Sales', 
                                    'Total_Profit', 'Nombre_Ventes', 'Age', 'Length of Service']].copy()
    performance_table['ROI Employé'] = (performance_table['Total_Profit'] / 
                                        (performance_table['Salary Monthly'] * 12)).round(2)
    performance_table = performance_table.sort_values('Total_Sales', ascending=False)
    
    # Formater les colonnes
    performance_table['Salary Monthly'] = performance_table['Salary Monthly'].apply(lambda x: f"${x:,.0f}")
    performance_table['Total_Sales'] = performance_table['Total_Sales'].apply(lambda x: f"${x:,.0f}")
    performance_table['Total_Profit'] = performance_table['Total_Profit'].apply(lambda x: f"${x:,.0f}")
    
    st.dataframe(performance_table, use_container_width=True)

with tab5:
    st.subheader("📋 Données brutes")
    
    # Sélecteur de dataset
    dataset_choice = st.radio("Choisir le dataset à afficher:", 
                              ["Employés", "Ventes", "Performance combinée"])
    
    if dataset_choice == "Employés":
        st.dataframe(df_employees_filtered, use_container_width=True)
        
        # Téléchargement
        csv = df_employees_filtered.to_csv(index=False).encode('utf-8')
        st.download_button(
            label="📥 Télécharger les données employés (CSV)",
            data=csv,
            file_name=f"employees_{datetime.now().strftime('%Y%m%d')}.csv",
            mime="text/csv"
        )
    
    elif dataset_choice == "Ventes":
        st.dataframe(df_sales_filtered, use_container_width=True)
        
        # Statistiques descriptives
        st.subheader("📊 Statistiques des ventes")
        st.dataframe(df_sales_filtered[['Sales', 'Profit', 'Cost of Sales', 'Order Qty']].describe(), 
                    use_container_width=True)
        
        # Téléchargement
        csv = df_sales_filtered.to_csv(index=False).encode('utf-8')
        st.download_button(
            label="📥 Télécharger les données ventes (CSV)",
            data=csv,
            file_name=f"sales_{datetime.now().strftime('%Y%m%d')}.csv",
            mime="text/csv"
        )
    
    else:  # Performance combinée
        st.dataframe(df_merged, use_container_width=True)
        
        # Téléchargement
        csv = df_merged.to_csv(index=False).encode('utf-8')
        st.download_button(
            label="📥 Télécharger les données combinées (CSV)",
            data=csv,
            file_name=f"performance_{datetime.now().strftime('%Y%m%d')}.csv",
            mime="text/csv"
        )

# Footer
st.markdown("---")
st.markdown("**Dashboard BI** - Analyse des employés et des ventes | Développé avec Streamlit")