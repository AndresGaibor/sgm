<!-- url: https://help.qlik.com/en-US/cloud-services/Subsystems/Hub/Content/Sense_Hub/Scripting/DateAndTimeFunctions/hour.htm -->
<!-- descargado: 2026-12-12 -->

# Hour

- 

 


 -->
 
 
 Chat now 


 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 


 hour Script and chart function | Qlik Cloud Help 
 
 
 
 
 
 
 
 

 
 
 


 

 
 


 
 
 
 
 



 
 
 
 

 
 
 


 
 
 
 

 
 

 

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
 hour Script and chart function
 Last updated: 2026-12-11 
 
This function returns an integer representing the hour when the fraction of the
 expression is interpreted as a time 
 according to the standard number interpretation. 

 
 Syntax:  

 
 hour( expression ) 
 

 
 Return data type: integer

 
2. Regional settings

 
Unless otherwise specified, the examples in this topic use the following date format: MM/DD/YYYY. The date format is specified in the SET DateFormat statement in your data load script. The default date formatting may be different in your system, due to your regional settings and other factors. You can change the formats in the examples below to suit your requirements. Or you can change the formats in your load script to match these examples. For more information, see Modifying regional settings for applications and scripts . 

 
Default regional settings in applications are based on the user profile. These regional format settings are not related to the language displayed in the Qlik Cloud user interface. Qlik Cloud will be displayed in the same language as the browser you are using.

 
If you are an application creator, you can set the default region for applications you create. For more information, see Setting your preferred regional settings for creating apps and scripts in Qlik Cloud Analytics .

 
 Function examples 
 
 
 
 
 Example 
 Result 
 
 
 
 
 
 
 hour( 
 '09:14:36' ) 
 

 
 The text string supplied is implicitly converted to a timestamp as it matches the timestamp format defined in the TimestampFormat variable . The expression returns 9. 
 
 
 
 
 hour( 
 '0.5555' ) 
 

 
 The expression returns 13 ( Because 0.5555 = 13:19:55 ). 
 
 
 
 
2. Example 1 – Variable (script)

 
 Load script and results 
 
Overview

 
Open the Data load editor and add the load script below to a new tab. 

 
The load script contains:

 
 
- 
 
A dataset containing transactions by timestamp

 
 
- 
 
The default TimeStamp system variable (M/D/YYYY h:mm:ss[.fff] TT) 

 
 
 
Create a field ' hour ', calculating when purchases took place.

 
Load script

 
 SET TimestampFormat='M/D/YYYY h:mm:ss[.fff] TT';
 
Transactions: 
 Load 
 *, 
 hour(date) as hour 
 ; 
Load 
* 
Inline 
[ 
id,date,amount 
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
 
 date 
 

 
 
- 
 
 hour 
 

 
 
 
 Results table 
 
 
 
 
 date 
 hour 
 
 
 
 
 2022-01-01 22:10:22 
 22 
 
 
 2022-01-02 08:35:54 
 8 
 
 
 2022-01-03 05:40:49 
 5 
 
 
 2022-01-03 14:21:53 
 14 
 
 
 2022-01-04 18:49:38 
 18 
 
 
 2022-01-04 22:58:34 
 22 
 
 
 2022-01-05 19:04:57 
 19 
 
 
 2022-01-05 19:34:46 
 19 
 
 
 2022-01-06 08:49:09 
 8 
 
 
 2022-01-06 11:29:38 
 11 
 
 
 
 
The values in the hour field are created by using the hour() function and passing the date as the expression in the preceding load statement.

 
 
 
2. Example 2 – Chart object (chart)

 
 Load script and chart expression 
 
Overview

 
Open the Data load editor and add the load script below to a new tab. 

 
The load script contains:

 
 
- 
 
 The same dataset from the first example.

 
 
- 
 
The default TimeStamp system variable (M/D/YYYY h:mm:ss[.fff] TT) .

 
 
 
However, in this example, the dataset, unchanged, is loaded into the application. The ‘ hour ’ values are calculated via a measure in a chart object.

 
Load Script 

 
 SET TimestampFormat='M/D/YYYY h:mm:ss[.fff] TT'; 
 
Transactions: 
Load 
* 
Inline 
[ 
id,date,amount 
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

 
Load the data and open a sheet. Create a new table and add this field as a dimension: date .

 
To calculate the ‘ hour ’, create the following measure:

 
 =hour(date) 
 

 
 Results table 
 
 
 
 
 due_date 
 =hour(date) 
 
 
 
 
 2022-01-01 22:10:22 
 22 
 
 
 2022-01-02 08:35:54 
 8 
 
 
 2022-01-03 05:40:49 
 5 
 
 
 2022-01-03 14:21:53 
 14 
 
 
 2022-01-04 18:49:38 
 18 
 
 
 2022-01-04 22:58:34 
 22 
 
 
 2022-01-05 19:04:57 
 19 
 
 
 2022-01-05 19:34:46 
 19 
 
 
 2022-01-06 08:49:09 
 8 
 
 
 2022-01-06 11:29:38 
 11 
 
 
 
 
The values for ‘ hour ’ are created by using the hour() function and passing the date as the expression in a measure for the chart object.

 
 
 
 
 
2. Variable

 
A variable in Qlik Sense is a container storing a static value or a calculation, for example a numeric or alphanumeric value.

 
 See:   Using variables in expressions 

 
 
2. Load script

 
The load script is a sequence of statements that defines what data to load and how to link the different loaded tables. It can be generated with the Data manager , or with the Data load editor , where it also can be viewed and edited.

 
 Similar terms : Script

 
 See : Loading and transforming data with scripting 

 
 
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

 
 
2. Field

 
A field contains values, loaded from a data source. At a basic level, a field corresponds to a column in a table. Fields are used to create dimensions and measures in visualizations.

 
 See : Fields 

 
 
2. Preceding load

 
A preceding load is a script construct that allows you to load from the following LOAD  or SELECT statement without specifying that source. Preceding loads are often faster than resident loads.

 
 See : Loading data from a previously loaded table 

 
 
2. Measure

 
A measure is a calculation base on one ore more aggregations. For example, the sum of sales is a single aggregation, while the sum of sales divided by the count of customers is a measure based on two aggregations. 

 
 Similar terms : Aggregation, calculation, metric

 
 See : Measures 

 
 
 
 
 
 
 
 
 
 


 
 
 
2.
