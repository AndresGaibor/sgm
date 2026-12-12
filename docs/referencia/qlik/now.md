<!-- url: https://help.qlik.com/en-US/cloud-services/Subsystems/Hub/Content/Sense_Hub/Scripting/DateAndTimeFunctions/now.htm -->
<!-- descargado: 2026-12-12 -->

# Now

- 

 


 -->
 
 
 Chat now 


 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 


 now Script and chart function | Qlik Cloud Help 
 
 
 
 
 
 
 
 

 
 
 


 

 
 


 
 
 
 
 



 
 
 
 

 
 
 


 
 
 
 

 
 

 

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
 now Script and chart function
 Last updated: 2026-12-11 
 
In Qlik Cloud , this function returns a timestamp in UTC format. The function returns values in the TimeStamp system variable format. The default timer_mode value is 1.

 Tip note 
 
In Qlik Cloud, now() uses UTC. If you need to return timestamps in other time zones, consider the following alternatives:

 
 
- 
 
Wrap the now() function in an expression that uses the converttolocaltime() function. For example: converttolocaltime(now(), 'Stockholm') 

 
 
- 
 
Use the localtime() function as a standalone expression. For example: LocalTime('Stockholm') 

 
 
 
 
 Syntax:  

 
 now( [ 
 timer_mode] ) 
 

 
 Return data type: dual

 
The now() function can be used either in the load script or in chart objects.

 
 Arguments 
 
 
 
 
 Argument 
 Description 
 
 
 
 
 
 timer_mode 
 
 
 
Can have the following values:

 
0 (time 
 at last finished data load) 1 (time at function call) 2 (time when the application was opened)

 Information note If you use the function in a data load script, timer_mode=0 will result in the time of the last finished data load, while timer_mode=1 will give the time of the function call in the current data load. 
 
 
 
 
 Tip note The now() function has a high-performance impact, which might result in scrolling issues if the function is used within tables' expressions. Whenever its use is not strictly necessary, we recommend using the today() function instead. If the use of now() is required in a layout, we recommend using the non-default settings now(0) or now(2) when possible, as they do not require constant recalculations. 
 
2. When to use now 

 
The now() function is commonly used as a component within an expression. For example, it can be used to calculate the time remaining in a product's lifecycle. The now() function would be used instead of the today() function when the expression requires the use of a fraction of a day.

 
The following table provides an explanation of the result returned by the now() function, given different values for the timer_mode argument:

 
 Function examples 
 
 
 
 
 
 timer_mode value 
 Result if used in load script 
 Result if used in chart object 
 
 
 
 
 0 
 Returns a timestamp, in the TimeStamp system variable format, of the last successful data reload prior to the latest data reload. 
 Returns a timestamp, in the TimeStamp system variable format, for the latest data reload. 
 
 
 
 
1

 
 Returns a timestamp, in the TimeStamp system variable format, for the latest data reload. 
 Returns a timestamp, in the TimeStamp system variable format, of the function call. 
 
 
 
 
2

 
 Returns a timestamp, in the TimeStamp system variable format, for when the user’s session in the application began. This will not be updated unless the user reloads the script. 
 Returns the timestamp, in the TimeStamp system variable format, for when the user’s session in the application began. This will be refreshed once a new session begins or the data in the application is reloaded. 
 
 
 
 
2. Regional settings

 
Unless otherwise specified, the examples in this topic use the following date format: MM/DD/YYYY. The date format is specified in the SET DateFormat statement in your data load script. The default date formatting may be different in your system, due to your regional settings and other factors. You can change the formats in the examples below to suit your requirements. Or you can change the formats in your load script to match these examples. For more information, see Modifying regional settings for applications and scripts . 

 
Default regional settings in applications are based on the user profile. These regional format settings are not related to the language displayed in the Qlik Cloud user interface. Qlik Cloud will be displayed in the same language as the browser you are using.

 
If you are an application creator, you can set the default region for applications you create. For more information, see Setting your preferred regional settings for creating apps and scripts in Qlik Cloud Analytics .

 
 
2. Example 1 – Generation of objects using load script

 Load script and results 
 
Overview

 
Open the Data load editor and add the load script below to a new tab.

 
This example creates three variables using the now() function. Each variable uses one of the timer_mode options to demonstrate their effect.

 
For the variables to demonstrate their purpose, reload the script and then, after a short period of time, reload the script a second time. This will result in the now(0) and now(1) variables showing different values, thereby correctly demonstrating their purpose.

 
Load script

 
 LET vPreviousDataLoad = now(0);
LET vCurrentDataLoad = now(1);
LET vApplicationOpened = now(2); 
 Results

 
Once the data has been loaded for a second time, create three textboxes using the directions below.

 
First, create a textbox for the data which has previously been loaded.

 
Do the following:

 
 
- 
 
Using the Text & Image chart object, create a textbox.

 
 
- 
 
Add the following measure to the object:

 
 =vPreviousDataLoad 
 

 
 
- 
 
Under Appearance , select Show titles and add the title 'Previous Reload Time' to the object.

 
 
 
Next, create a textbox for the data which is currently being loaded.

 
Do the following:

 
 
- 
 
Using the Text & Image chart object, create a textbox.

 
 
- 
 
Add the following measure to the object:

 
 =vCurrentDataLoad 
 

 
 
- 
 
Under Appearance , select Show titles and add the title 'Current Reload Time' to the object.

 
 
 
Create a final textbox to show when the user's session in the application was started.

 
Do the following:

 
 
- 
 
Using the Text & Image chart object, create a textbox.

 
 
- 
 
Add the following measure to the object:

 
 =vApplicationOpened 
 

 
 
- 
 
Under Appearance , select Show titles and add the title 'User Session Started' to the object.

 
 
 
 
 now() load script variables

 
 
 
The above image shows example values for each of the created variables. For example, the values could be as follows:

 
 
- 
 
Previous Reload Time: 6/22/2022 8:54:03 AM

 
 
- 
 
Current Reload Time: 6/22/2022 9:02:08 AM

 
 
- 
 
User Session Began: 6/22/2022 8:40:40 AM

 
 
 
 
 
 
2. Example 2 – Generation of objects without load script

 Load script and chart expression 
 
Overview

 
In this example, you will create three chart objects using the now() function, without loading any variables or data into the application. Each chart object uses one of the timer_mode options to demonstrate their effect.

 
There is no load script for this example.

 
Do the following:

 
 
- 
 
Open the Data load editor.

 
 
- 
 
Without changing the existing load script, click Load data .

 
 
- 
 
After a short period of time, load the script a second time.

 
 
 
Results

 
Once the data has been loaded for a second time, create three textboxes.

 
First, create a textbox for the latest data reload.

 
Do the following:

 
 
- 
 
Using the Text & Image chart object, create a textbox.

 
 
- 
 
Add the following measure .

 
 =now(0) 
 

 
 
- 
 
Under Appearance , select Show titles and add the title 'Latest Data Reload' to the object.

 
 
 
Next, create a textbox to show the current time.

 
Do the following:

 
 
- 
 
Using the Text & Image chart object, create a textbox.

 
 
- 
 
Add the following measure:

 
 =now(1) 
 

 
 
- 
 
Under Appearance , select Show titles and add the title 'Current Time' to the object.

 
 
 
Create a final textbox to show when the user's session in the application was started.

 
Do the following:

 
 
- 
 
Using the Text & Image chart object, create a textbox.

 
 
- 
 
Add the following measure:

 
 =now(2) 
 

 
 
- 
 
Under Appearance , select Show titles and add the title 'User Session Began' to the object.

 
 
 
 
 now() chart object examples

 
 
 
The above image shows example values for each of the created objects. For example, the values could be as follows:

 
 
- 
 
Latest Data Reload: 6/22/2022 9:02:08 AM

 
 
- 
 
Current Time: 6/22/2022 9:25:16 AM

 
 
- 
 
User Session Began: 6/22/2022 8:40:40 AM

 
 
 
The 'Latest Data Reload' chart object uses a timer_mode value of 0. This returns the timestamp for the last time the data was successfully reloaded.

 
The 'Current Time' chart object uses a timer_mode value of 1. This returns the current time according to the system clock. If the sheet or object is refreshed, this value will be updated.

 

The 'User Session Began' chart object uses a timer_mode value of 2. This returns the timestamp for when the application was opened, and the user’s session began.

 
 
 
 
2. Example 3 – Scenario

 Load script and chart expression 
 
Overview

 
Open the Data load editor and add the load script below to a new section. 

 
The load script contains:

 
 
- 
 
A dataset consisting of inventory for a cryptocurrency mining operation, which is loaded into a table called Inventory .

 
 
- 
 
Data with the following fields: id , purchase_date , and wph (watts per hour).

 
 
 
The user would like a table that displays, by id , the total cost each mining rig has incurred in the month so far, in terms of power consumption.

 
This value should update whenever the chart object is refreshed. The current cost of electricity is $0.0678 per kWH.

 
Load script

 
 SET DateFormat='MM/DD/YYYY';

Inventory:
Load
*
Inline 
[
id,purchase_date,wph
8188,1/7/2022,1123
8189,1/19/2022,1432
8190,2/28/2022,1227
8191,2/5/2022,1322
8192,3/16/2022,1273
8193,4/1/2022,1123
8194,5/7/2022,1342
8195,5/16/2022,2342
8196,6/15/2022,1231
8197,6/26/2022,1231
8198,7/9/2022,1123
8199,7/22/2022,1212
8200,7/23/2022,1223
8201,7/27/2022,1232
8202,8/2/2022,1232
8203,8/8/2022,1211
8204,8/19/2022,1243
8205,9/26/2022,1322
8206,10/14/2022,1133
8207,10/29/2022,1231
]; 
 Results

 
Load the data and open a sheet. Create a new table and add this field as a dimension:  id .

 
Create the following measure:

 
 =(now(1)-monthstart(now(1)))*24*wph/1000*0.0678 
 

 
If the chart object was refreshed at 6/22/2022 10:39:05 AM, it would return the following results:

 
 Results table 
 
 
 
 
 id 
 =(now(1)-monthstart(now(1)))*24*wph/1000*0.0678 
 
 
 
 
 8188 
 $39.18 
 
 
 8189 
 $49.97 
 
 
 8190 
 $42.81 
 
 
 8191 
 $46.13 
 
 
 8192 
 $44.42 
 
 
 8193 
 $39.18 
 
 
 8194 
 $46.83 
 
 
 8195 
 $81.72 
 
 
 8196 
 $42.95 
 
 
 8197 
 $42.95 
 
 
 8198 
 $39.18 
 
 
 8199 
 $42.29 
 
 
 8200 
 $42.67 
 
 
 8201 
 $42.99 
 
 
 8202 
 $42.99 
 
 
 8203 
 $42.25 
 
 
 8204 
 $43.37 
 
 
 8205 
 $46.13 
 
 
 8206 
 $39.53 
 
 
 
 
The user would like the object results to refresh every time the object is refreshed. Therefore, the timer_mode argument of supplied for instances of the now() function in the expression. The timestamp for the start of the month, identified by using the now() function as the timestamp argument in the monthstart() function, is subtracted from the current time which is identified by the now() function. This provides the total amount of time that has elapsed so far this month, in days.

 
This value is multiplied by 24 (the number of hours in a day) and then by the value in the wph field .

 
To convert from watts per hour to kilowatts per hour, the result is divided by 1000 before finally being multiplied by the kWH rate supplied.

 
 
 
2. Learn more

 
 
- 
 
 localtime Script and chart function 
 

 
 
- 
 
 converttolocaltime Script and chart function 
 

 
 
 
 
 
 
2. Load script

 
The load script is a sequence of statements that defines what data to load and how to link the different loaded tables. It can be generated with the Data manager , or with the Data load editor , where it also can be viewed and edited.

 
 Similar terms : Script

 
 See : Loading and transforming data with scripting 

 
 
2. Chart

 
Charts are objects where calculations, aggregations, and groupings can be made. Graphical visualizations, such as bar charts and pie charts are common examples, but also non-graphical objects such as pivot tables are charts. 

 
A chart consists of dimensions and measures, where the measures are calculated once per dimensional value. If the chart contains multiple dimensions, the measures are calculated once per combination of dimensional values.

 
 Similar terms : Visualization, Hypercube, Cube

 
 See : Choosing the right visualization 

 
 
2. Variable

 
A variable in Qlik Sense is a container storing a static value or a calculation, for example a numeric or alphanumeric value.

 
 See:   Using variables in expressions 

 
 
2. Data load editor 
 

 
The Data load editor is a script editor that allows you to build and customize the script that loads data into your application.

 
 Similar terms : Script editor

 
 See : Loading and transforming data with scripting 

 
 
2. Variable

 
A variable in Qlik Sense is a container storing a static value or a calculation, for example a numeric or alphanumeric value.

 
 See:   Using variables in expressions 

 
 
2. Measure

 
A measure is a calculation base on one ore more aggregations. For example, the sum of sales is a single aggregation, while the sum of sales divided by the count of customers is a measure based on two aggregations. 

 
 Similar terms : Aggregation, calculation, metric

 
 See : Measures 

 
 
2. Sheet

 
Sheets are components of Qlik Sense applications. They present visualizations to application users so they can explore, analyze, and discover data. Sheets can be public or private.

 
 Similar terms : Dashboard, worksheet

 
 See :  Sheet view 

 
 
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

 
 
 
 
 
 
 
 
 
 


 
 
 
2.
