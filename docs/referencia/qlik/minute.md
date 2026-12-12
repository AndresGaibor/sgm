<!-- url: https://help.qlik.com/en-US/cloud-services/Subsystems/Hub/Content/Sense_Hub/Scripting/DateAndTimeFunctions/minute.htm -->
<!-- descargado: 2026-12-12 -->

# Minute

- 

 


 -->
 
 
 Chat now 


 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 


 minute Script and chart function | Qlik Cloud Help 
 
 
 
 
 
 
 
 

 
 
 


 

 
 


 
 
 
 
 



 
 
 
 

 
 
 


 
 
 
 

 
 

 

 Skip to main content 
 Skip to complementary content 

 

 
 
 Close 
 
 
 Loading SearchUnify's search 
 
 If you need assistance with your product, please contact Qlik Support. 
 Qlik Customer Portal 
 
 
 
 

 



 
 


 
 
 
 
 
 
 
 

 
 
 

 



 
 

 

 
 
 Leave your feedback here 
 
 
 
 
 
 
 

 
 
 
 
 

 

 
 Qlik Cloud 

 
- Analyzing data 
 
- Loading and modeling analytics data 
 
- Loading analytics data 
 
- Script syntax and chart functions 
 
- Script and chart functions 
 
- Date and time functions 
 
 



 
 
 
 Expand/Collapse all 
1. 
 minute Script and chart function
 Last updated: 2026-12-11 
 
This function returns an integer representing the minute when the fraction 
 of the expression is interpreted as a time 
 according to the standard number interpretation.

 
 Syntax:  

 
 minute( expression ) 
 

 
 Return data type: integer

 
2. When to use minute 

 
The minute() function is useful when you would like to compare aggregations by minute. For example, you could use the function if you would like to see activity count distribution by minute.

 
These dimensions can be created either in the load script by using the function to create a field in a Master Calendar table. Alternatively, they can be used directly in a chart as a calculated dimension.

 
 Function examples 
 
 
 
 
 Example 
 Result 
 
 
 
 
 
 
 minute ( 
 '09:14:36' ) 
 

 
 Returns 14. 
 
 
 
 
 minute ( 
 '0.5555' ) 
 

 
 Returns 19 ( Because 0.5555 = 13:19:55 ). 
 
 
 
 
2. Regional settings

 
Unless otherwise specified, the examples in this topic use the following date format: MM/DD/YYYY. The date format is specified in the SET DateFormat statement in your data load script. The default date formatting may be different in your system, due to your regional settings and other factors. You can change the formats in the examples below to suit your requirements. Or you can change the formats in your load script to match these examples. For more information, see Modifying regional settings for applications and scripts . 

 
Default regional settings in applications are based on the user profile. These regional format settings are not related to the language displayed in the Qlik Cloud user interface. Qlik Cloud will be displayed in the same language as the browser you are using.

 
If you are an application creator, you can set the default region for applications you create. For more information, see Setting your preferred regional settings for creating apps and scripts in Qlik Cloud Analytics .

 
 
2. Example 1 – Variable (script)

 Load script and results 
 
Overview

 
Open the Data load editor and add the load script below to a new section. 

 
The load script contains:

 
 
- 
 
A dataset containing transactions by timestamp, which is loaded into a table called Transactions .

 
 
- 
 
The default TimeStamp system variable ( M/D/YYYY h:mm:ss[.fff] TT ) is used.

 
 
- 
 
The creation of a field, minute , to calculate when transactions took place.

 
 
 
Load script

 
 SET TimestampFormat='M/D/YYYY h:mm:ss[.fff] TT';

Transactions:
 Load
 *,
 minute(timestamp) as minute
 ;
Load
*
Inline 
[
id,timestamp,amount
9497,'2022-01-05 19:04:57',47.25,
9498,'2022-01-03 14:21:53',51.75,
9499,'2022-01-03 05:40:49',73.53,
9500,'2022-01-04 18:49:38',15.35,
9501,'2022-01-01 22:10:22',31.43,
9502,'2022-01-05 19:34:46',13.24,
9503,'2022-01-04 22:58:34',74.34,
9504,'2022-01-06 11:29:38',50.00,
9505,'2022-01-02 08:35:54',36.34,
9506,'2022-01-06 08:49:09',74.23
]; 
 Results

 
Load the data and open a sheet. Create a new table and add these fields as dimensions:

 
 
- 
 
 timestamp 
 

 
 
- 
 
 minute 
 

 
 
 
 Results table 
 
 
 
 
 timestamp 
 minute 
 
 
 
 
 2022-01-01 22:10:22 
 10 
 
 
 2022-01-02 08:35:54 
 35 
 
 
 2022-01-03 05:40:49 
 40 
 
 
 2022-01-03 14:21:53 
 21 
 
 
 2022-01-04 18:49:38 
 49 
 
 
 2022-01-04 22:58:34 
 58 
 
 
 2022-01-05 19:04:57 
 4 
 
 
 2022-01-05 19:34:46 
 34 
 
 
 2022-01-06 08:49:09 
 49 
 
 
 2022-01-06 11:29:38 
 29 
 
 
 
 
The values in the minute field are created by using the minute() function and passing the timestamp as the expression in the preceding load statement.

 
 
 
 
2. Example 2 – Chart object (chart)

 Load script and chart expression 
 
Overview

 
Open the Data load editor and add the load script below to a new section. 

 
The load script contains:

 
 
- 
 
The same dataset and scenario as the first example.

 
 
- 
 
The default TimeStamp system variable ( M/D/YYYY h:mm:ss[.fff] TT ) is used.

 
 
 
However, in this example, the unchanged dataset is loaded into the application. The minute values are calculated via a measure in a chart object.

 
Load script

 
 SET TimestampFormat='M/D/YYYY h:mm:ss[.fff] TT';

Transactions:
Load
*
Inline 
[
id,timestamp,amount
9497,'2022-01-05 19:04:57',47.25,
9498,'2022-01-03 14:21:53',51.75,
9499,'2022-01-03 05:40:49',73.53,
9500,'2022-01-04 18:49:38',15.35,
9501,'2022-01-01 22:10:22',31.43,
9502,'2022-01-05 19:34:46',13.24,
9503,'2022-01-04 22:58:34',74.34,
9504,'2022-01-06 11:29:38',50.00,
9505,'2022-01-02 08:35:54',36.34,
9506,'2022-01-06 08:49:09',74.23
]; 
 Results

 
Load the data and open a sheet. Create a new table and add this field as a dimension: timestamp .

 
Create the following measure:

 
 =minute(timestamp) 
 

 
 Results table 
 
 
 
 
 timestamp 
 minute 
 
 
 
 
 2022-01-01 22:10:22 
 10 
 
 
 2022-01-02 08:35:54 
 35 
 
 
 2022-01-03 05:40:49 
 40 
 
 
 2022-01-03 14:21:53 
 21 
 
 
 2022-01-04 18:49:38 
 49 
 
 
 2022-01-04 22:58:34 
 58 
 
 
 2022-01-05 19:04:57 
 4 
 
 
 2022-01-05 19:34:46 
 34 
 
 
 2022-01-06 08:49:09 
 49 
 
 
 2022-01-06 11:29:38 
 29 
 
 
 
 
The values for minute are created by using the minute() function and passing the timestamp as the expression in a measure for the chart object.

 
 
 
 
2. Example 3 – Scenario

 Load script and chart expression 
 
Overview

 
Open the Data load editor and add the load script below to a new section. 

 
The load script contains:

 
 
- 
 
A dataset of timestamps, which is generated to represent entries at a ticket barrier.

 
 
- 
 
Information with each timestamp and its corresponding id , which is loaded into a table called Ticket_Barrier_Tracker .

 
 
- 
 
The default TimeStamp system variable ( M/D/YYYY h:mm:ss[.fff] TT ) is used.

 
 
 
The user would like a chart object that shows, by minute, the count of barrier entries.

 
Load script

 
 SET TimestampFormat='M/D/YYYY h:mm:ss[.fff] TT';

tmpTimeStampCreator:
 load 
 *
 where year(date)=2022;
load
 date(recno()+makedate(2021,12,31)) as date
AutoGenerate 1;

join load
 maketime(floor(rand()*24),floor(rand()*59),floor(rand()*59)) as time
autogenerate 10000;

Ticket_Barrier_Tracker:
load
 recno() as id,
 timestamp(date + time) as timestamp
resident tmpTimeStampCreator;

drop table tmpTimeStampCreator; 
 Results

 
Do the following:

 
 
- 
 
Load the data and open a sheet . Create a new table.

 
 
- 
 
Create a calculated dimension using the following expression:

 
 =minute(timestamp) 
 

 
 
- 
 
Add the following aggregation measure to calculate total count of entries:

 
 =count(id) 
 

 
 
- 
 
Set the measure's Number formatting to Money .

 
 
 
 Results table 
 
 
 
 
 minute(timestamp) 
 =count(id) 
 
 
 
 
 0 
 174 
 
 
 1 
 171 
 
 
 2 
 175 
 
 
 3 
 165 
 
 
 4 
 188 
 
 
 5 
 176 
 
 
 6 
 158 
 
 
 7 
 187 
 
 
 8 
 178 
 
 
 9 
 178 
 
 
 10 
 197 
 
 
 11 
 161 
 
 
 12 
 166 
 
 
 13 
 184 
 
 
 14 
 159 
 
 
 15 
 161 
 
 
 16 
 152 
 
 
 17 
 160 
 
 
 18 
 176 
 
 
 19 
 164 
 
 
 20 
 170 
 
 
 21 
 170 
 
 
 22 
 142 
 
 
 23 
 145 
 
 
 24 
 155 
 
 
 + 35 more rows 
   
 
 
 
 
 
 
 
 
2. Dimension

 
3. In Analytics Services :

 
A dimension is an entity used to categorize data in a chart. For example, the slices in a pie chart or the bars of a bar chart represent individual values in a dimension. Dimensions are often a single field with discrete values, but can also be calculated in an expression.

 
 Similar terms : Category, group

 
 See : Data grouping with dimensions 

 
3. In Data Integration :

 
A dimension is a dataset in a data mart that forms part of the star schema. Dimension datasets hold the descriptive information for all related fields that are included in the fact table’s records. A few common examples of dimension datasets are Customer and Product. Since the data in a dimension dataset is often denormalized, dimension datasets have a large number of columns. 

 
 See : Creating and managing data marts 

 
 
2. Load script

 
The load script is a sequence of statements that defines what data to load and how to link the different loaded tables. It can be generated with the Data manager , or with the Data load editor , where it also can be viewed and edited.

 
 Similar terms : Script

 
 See : Loading and transforming data with scripting 

 
 
2. Field

 
A field contains values, loaded from a data source. At a basic level, a field corresponds to a column in a table. Fields are used to create dimensions and measures in visualizations.

 
 See : Fields 

 
 
2. Chart

 
Charts are objects where calculations, aggregations, and groupings can be made. Graphical visualizations, such as bar charts and pie charts are common examples, but also non-graphical objects such as pivot tables are charts. 

 
A chart consists of dimensions and measures, where the measures are calculated once per dimensional value. If the chart contains multiple dimensions, the measures are calculated once per combination of dimensional values.

 
 Similar terms : Visualization, Hypercube, Cube

 
 See : Choosing the right visualization 

 
 
2. Dataset

 
The term dataset is sometimes synonymous with table. It can refer to the original source table, the table after undergoing transformations, or the fact and dimension tables in a data mart.

 
It can also refer to a logical table, where there are several instance tables and views:

 
 
- 
 
Current data

 
 
- 
 
History, which holds previous versions of the table

 
 
- 
 
Changes

 
 
 
 See: Managing datasets 

 
 
2. Variable

 
A variable in Qlik Sense is a container storing a static value or a calculation, for example a numeric or alphanumeric value.

 
 See:   Using variables in expressions 

 
 
2. Preceding load

 
A preceding load is a script construct that allows you to load from the following LOAD  or SELECT statement without specifying that source. Preceding loads are often faster than resident loads.

 
 See : Loading data from a previously loaded table 

 
 
2. Measure

 
A measure is a calculation base on one ore more aggregations. For example, the sum of sales is a single aggregation, while the sum of sales divided by the count of customers is a measure based on two aggregations. 

 
 Similar terms : Aggregation, calculation, metric

 
 See : Measures 

 
 
2. Sheet

 
Sheets are components of Qlik Sense applications. They present visualizations to application users so they can explore, analyze, and discover data. Sheets can be public or private.

 
 Similar terms : Dashboard, worksheet

 
 See :  Sheet view 

 
 
2. Aggregation

 
An aggregation is a calculation using multiple records in the source tables. Often it is a single field aggregated with a function such as sum, count, min, max, or average. For example, the sum of sales.

 
 Similar terms : Calculation, Measure, Metric

 
 See : Measures 

 
 
 
 
 
 
 
 
 
 


 
 
 
2.
