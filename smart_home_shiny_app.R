# ============================================
# SMART HOME DEVICE USAGE – SHINY GUI APP
# ============================================
library(shiny)
library(tidyverse)
library(ggplot2)
library(DT)
library(hexbin)

ui <- fluidPage(
 
 titlePanel("Smart Home Device Usage - Visualization Dashboard"),
 
 sidebarLayout(
 sidebarPanel(
 fileInput("file", "Upload Smart_Home_Device_Usage.csv",
 accept = ".csv"),
 
 hr(),
 h4("Select Plot to Display"),
 selectInput("plotType", "Choose a Visualization:", 
 choices = c(
 "Energy Saving Mode by Region",
 "Home Automation Level by House Type",
 "Device Adoption by Gender",
 "Histogram: Daily Device Usage Hours",
 "Histogram: WiFi Speed",
 "Histogram: Electricity Usage by Region",
 "Boxplot: Electricity Usage by Automation Level",
 "Boxplot: WiFi Speed by Region",
 "Boxplot: Outliers by House Type",
 "2D Bin: WiFi Speed vs Device Usage Hours",
 "Hexbin: Electricity Usage vs Residents",
 "Scatter: WiFi Speed vs Electricity Usage",
 "Scatter: Device Usage vs Smart Lights",
 "Violin: Usage Hours by Gender",
 "Density: Electricity Usage by Automation Level"
 )),
 hr(),
 h4("Data Output Options"),
 checkboxInput("showSummary", "Show Summary Statistics", FALSE),
 checkboxInput("showHead", "Show First 10 Rows", FALSE),
 checkboxInput("showStructure", "Show Dataset Structure", FALSE)
 ),
 
 mainPanel(
 tabsetPanel(
 tabPanel("Plot", plotOutput("plotArea", height = "500px")),
 tabPanel("Data View", DTOutput("dataTable")),
 tabPanel("Summary", verbatimTextOutput("summary")),
 tabPanel("Structure", verbatimTextOutput("structure"))
 )
 )
 )
)

server <- function(input, output) {
 
 dataset <- reactive({
 req(input$file)
 read_csv(input$file$datapath)
 })
 
 # =========================== DATA VIEWS ============================
 
 output$dataTable <- renderDT({
 req(dataset())
 datatable(dataset())
 })
 
 output$summary <- renderPrint({
 req(dataset())
 if (input$showSummary) summary(dataset())
 })
 
 output$structure <- renderPrint({
 req(dataset())
 if (input$showStructure) glimpse(dataset())
 })
 
 # =========================== PLOTS =============================
 
 output$plotArea <- renderPlot({
 
 req(dataset())
 df <- dataset()
 
 plotType <- input$plotType
 
 # ------------------------ Bar Plots ------------------------
 if (plotType == "Energy Saving Mode by Region") {
 ggplot(df, aes(x = Region, fill = Energy_Saving_Mode)) +
 geom_bar() +
 labs(title = "Energy Saving Mode by Region", x = "Region", y = "Count") +
 theme_minimal()
 }
 
 else if (plotType == "Home Automation Level by House Type") {
 ggplot(df, aes(x = House_Type, fill = Home_Automation_Level)) +
 geom_bar(position = "dodge") +
 labs(title = "Home Automation Level by House Type")
 }
 
 else if (plotType == "Device Adoption by Gender") {
 ggplot(df, aes(x = Gender, fill = Energy_Saving_Mode)) +
 geom_bar(position = "dodge") +
 labs(title = "Device Adoption by Gender")
 }
 
 # ------------------------ Histograms ------------------------
 else if (plotType == "Histogram: Daily Device Usage Hours") {
 ggplot(df, aes(x = Daily_Device_Usage_Hours)) +
 geom_histogram(binwidth = 1, fill = "skyblue") +
 labs(title = "Distribution of Daily Device Usage Hours")
 }
 
 else if (plotType == "Histogram: WiFi Speed") {
 ggplot(df, aes(x = WiFi_Speed_Mbps)) +
 geom_histogram(binwidth = 10, fill = "lightgreen") +
 labs(title = "WiFi Speed Distribution")
 }
 
 else if (plotType == "Histogram: Electricity Usage by Region") {
 ggplot(df, aes(x = Monthly_Electricity_Usage_kWh, fill = Region)) +
 geom_histogram(position = "identity", alpha = 0.6) +
 labs(title = "Electricity Usage Distribution: Urban vs Rural")
 }
 
 # ------------------------ Box Plots ------------------------
 else if (plotType == "Boxplot: Electricity Usage by Automation Level") {
 ggplot(df, aes(x = Home_Automation_Level, y = Monthly_Electricity_Usage_kWh, fill = Home_Automation_Level)) +
 geom_boxplot() +
 labs(title = "Electricity Usage by Home Automation Level")
 }
 
 else if (plotType == "Boxplot: WiFi Speed by Region") {
 ggplot(df, aes(x = Region, y = WiFi_Speed_Mbps, fill = Region)) +
 geom_boxplot() +
 labs(title = "WiFi Speed by Region")
 }
 
 else if (plotType == "Boxplot: Outliers by House Type") {
 ggplot(df, aes(x = House_Type, y = Monthly_Electricity_Usage_kWh)) +
 geom_boxplot(outlier.colour = "red") +
 labs(title = "Outliers in Electricity Usage by House Type")
 }
 
 # ------------------------ 2D BIN & HEX ------------------------
 else if (plotType == "2D Bin: WiFi Speed vs Device Usage Hours") {
 ggplot(df, aes(x = WiFi_Speed_Mbps, y = Daily_Device_Usage_Hours)) +
 geom_bin2d() +
 labs(title = "WiFi Speed vs Device Usage (Bin2D)")
 }
 
 else if (plotType == "Hexbin: Electricity Usage vs Residents") {
 ggplot(df, aes(x = Monthly_Electricity_Usage_kWh, y = Number_of_Residents)) +
 geom_hex() +
 labs(title = "Electricity Usage vs Number of Residents (Hexbin)")
 }
 
 # ------------------------ Scatter + Regression ------------------------
 else if (plotType == "Scatter: WiFi Speed vs Electricity Usage") {
 ggplot(df, aes(x = WiFi_Speed_Mbps, y = Monthly_Electricity_Usage_kWh)) +
 geom_point() +
 geom_smooth(method = "lm", se = FALSE, color = "red") +
 labs(title = "WiFi Speed vs Monthly Electricity Usage")
 }
 
 else if (plotType == "Scatter: Device Usage vs Smart Lights") {
 ggplot(df, aes(x = Daily_Device_Usage_Hours, y = Smart_Lights_Count)) +
 geom_point() +
 geom_smooth(method = "lm") +
 labs(title = "Device Usage vs Smart Lights Count")
 }
 
 # ------------------------ Violin & Density ------------------------
 else if (plotType == "Violin: Usage Hours by Gender") {
 ggplot(df, aes(x = Gender, y = Daily_Device_Usage_Hours, fill = Gender)) +
 geom_violin(trim = FALSE) +
 geom_boxplot(width = 0.1) +
 labs(title = "Device Usage Hours by Gender")
 }
 
 else if (plotType == "Density: Electricity Usage by Automation Level") {
 ggplot(df, aes(x = Monthly_Electricity_Usage_kWh, fill = Home_Automation_Level)) +
 geom_density(alpha = 0.5) +
 labs(title = "Electricity Usage Density by Automation Level")
 }
 
 })
}

shinyApp(ui, server)
