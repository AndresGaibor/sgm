<!-- url: https://help.qlik.com/en-US/cloud-services/Subsystems/Hub/Content/Sense_Hub/Scripting/DateAndTimeFunctions/today.htm -->
<!-- descargado: 2026-12-12 -->

# Today

- 

 


 -->
 
 
 Chat now 


 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 


 today Script and chart function | Qlik Cloud Help 
 
 
 
 
 
 
 
 

 
 
 


 

 
 


 
 
 
 
 



 
 
 
 

 
 
 


 
 
 
 

 
 

 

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
 today Script and chart function
 Last updated: 2026-12-11 
 

 This function returns the current date, evaluated as per UTC time. The function returns values in the DateFormat system variable format.

 
 
 Syntax:  

 
 today( [ 
 timer_mode] ) 
 

 
 Return data type: dual

 
The today() function can be used either in the load script or in chart objects.

 
The default timer_mode value is 1.

 
 Arguments 
 
 
 
 
 Argument 
 Description 
 
 
 
 
 
 timer_mode 
 
 
 
Can have the following values:

 
0 (day of last finished data load) 1 (day of function call) 2 (day when the application was opened)

 Information note If you use the function in a load script, timer_mode=0 will result in the day of the last finished data load, while timer_mode=1 will give the day of the current data load. 
 
 
 
 
 
 Function examples 
 
 
 
 
 
 timer_mode value 
 Result if used in load script 
 Result if used in chart object 
 
 
 
 
 0 
 Returns a date, in the DateFormat system variable format, of the last successful data reload prior to the latest data reload. 
 Returns a date, in the DateFormat system variable format, for the latest data reload. 
 
 
 
 
1

 
 Returns a date, in the DateFormat system variable format, for the latest data reload. 
 Returns a date, in the DateFormat system variable format, of the function call. 
 
 
 
 
2

 
 Returns a date, in the DateFormat system variable format, for when the user’s session in the application began. This will not be updated unless the user reloads the script. 
 Returns the date, in the DateFormat system variable format, for when the user’s session in the application began. This will be refreshed once a new session begins or the data in the application is reloaded. 
 
 
 
 
2. When to use today 

 
The today() function is commonly used as a component within an expression. For example, it can be used to calculate the interest that has accumulated in a month up to the current date. 

 
The following table provides an explanation of the result returned by the today() function, given different values for the timer_mode argument:

 
2. Regional settings

 
Unless otherwise specified, the examples in this topic use the following date format: MM/DD/YYYY. The date format is specified in the SET DateFormat statement in your data load script. The default date formatting may be different in your system, due to your regional settings and other factors. You can change the formats in the examples below to suit your requirements. Or you can change the formats in your load script to match these examples. For more information, see Modifying regional settings for applications and scripts . 

 
Default regional settings in applications are based on the user profile. These regional format settings are not related to the language displayed in the Qlik Cloud user interface. Qlik Cloud will be displayed in the same language as the browser you are using.

 
If you are an application creator, you can set the default region for applications you create. For more information, see Setting your preferred regional settings for creating apps and scripts in Qlik Cloud Analytics .

 
 
2. Example 1 – Generation of objects using load script

 Load script and results 
 
Overview

 
The following example creates three variables using the today() function. Each variable uses one of the timer_mode options to demonstrate their effect.

 
For the variables to demonstrate their purpose, reload the script and then, after 24 hours, reload the script a second time. This will result in the today(0) and today(1) variables showing different values, thereby correctly demonstrating their purpose.

 
Load script

 
 LET vPreviousDataLoad = today(0);
LET vCurrentDataLoad = today(1);
LET vApplicationOpened = today(2); 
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

 
 
 
 
Diagram of variables created using today() function in load script

 
 
 
The above image shows example values for each of the created variables. For example, the values could be as follows:

 
 
- 
 
Previous Reload Time: 06/22/2022

 
 
- 
 
Current Reload Time: 06/23/2022

 
 
- 
 
User Session Began: 06/23/2022

 
 
 
 
 
 
2. Example 2 – Generation of objects without load script

 Load script and chart expression 
 
Overview

 
The following example creates three chart objects using the today() function. Each chart object uses one of the timer_mode options to demonstrate their effect.

 
There is no load script for this example.

 
Results

 
Once the data has been loaded for a second time, create three textboxes.

 
First, create a textbox for the latest data reload.

 
Do the following:

 
 
- 
 
Using the Text & Image chart object, create a textbox.

 
 
- 
 
Add the following measure .

 
 =today(0) 
 

 
 
- 
 
Under Appearance , select Show titles and add the title 'Latest Data Reload' to the object.

 
 
 
Next, create a textbox to show the current time.

 
Do the following:

 
 
- 
 
Using the Text & Image chart object, create a textbox.

 
 
- 
 
Add the following measure:

 
 =today(1) 
 

 
 
- 
 
Under Appearance , select Show titles and add the title 'Current Time' to the object.

 
 
 
Create a final textbox to show when the user's session in the application was started.

 
Do the following:

 
 
- 
 
Using the Text & Image chart object, create a textbox.

 
 
- 
 
Add the following measure:

 
 =today(2) 
 

 
 
- 
 
Under Appearance , select Show titles and add the title 'User Session Began' to the object.

 
 
 
 
Diagram of objects created using today() function without load script

 
 
 
The above image shows example values for each of the created objects. For example, the values could be as follows:

 
 
- 
 
Latest Data Reload: 06/23/2022

 
 
- 
 
Current Time: 06/23/2022

 
 
- 
 
User Session Began: 06/23/2022

 
 
 
The 'Latest Data Reload' chart object uses a timer_mode value of 0. This returns the timestamp for the last time the data was successfully reloaded.
 

 
The 'Current Time' chart object uses a timer_mode value of 1. This returns the current time according to the system clock. If the sheet or object is refreshed, this value will be updated.

 

 The 'User Session Began' chart object uses a timer_mode value of 2. This returns the timestamp for when the application was opened, and the user’s session began.

 
 
 
 
2. Example 3 – Scenario

 Load script and chart expression 
 
Overview

 
Open the Data load editor and add the load script below to a new section. 

 
The load script contains:

 
 
- 
 
A dataset containing a set of loan balances, which is loaded into a table called Loans .

 
 
- 
 
Table data with fields for loan ID, balance at the start of the month, and the simple interest rate charged on each loan per annum.

 
 
 
The end user would like a chart object that displays, by loan ID, the current interest that has been accrued on each loan in the month to date. Although the application is only reloaded once per week, the user would like the results to be refreshed whenever the object or application is refreshed.

 
Load script

 
 Loans:
Load
*
Inline 
[
loan_id,start_balance,rate
8188,$10000.00,0.024
8189,$15000.00,0.057
8190,$17500.00,0.024
8191,$21000.00,0.034
8192,$90000.00,0.084
]; 
 Results

 
Do the following:

 
 
- 
 
Load the data and open a sheet. Create a new table.

 
 
- 
 
Add the following fields as dimensions .

 
 
 
 loan_id 
 

 
 
- 
 
 start_balance 
 

 
 
 
 
- 
 
Next, create a measure to calculate accumulated interest:

 
 =start_balance*(rate*(today(1)-monthstart(today(1)))/365) 
 

 
 
- 
 
Set the measure's Number formatting to Money .

 
 
 
 Results table 
 
 
 
 
 
 loan_id 
 start_balance 
 =start_balance*(rate*(today(1)-monthstart(today(1)))/365) 
 
 
 
 
 8188 
 $10000.00 
 $16.44 
 
 
 8189 
 $15000.00 
 $58.56 
 
 
 8190 
 $17500.00 
 $28.77 
 
 
 8191 
 $21000.00 
 $48.90 
 
 
 8192 
 $90000.00 
 $517.81 
 
 
 
 
The monthstart() function, using the today() function to return today’s date as its only argument, returns the start date of the current month. By subtracting that result from the current date, again using the today() function, the expression returns the number of days that have elapsed so far this month.

 
This value is then multiplied by the interest rate and divided by 365 to return the effective interest rate incurred for this period. The result is then multiplied by the starting balance of the loan to return the interest that has been accrued so far this month.

 

Because the value of 1 is used as the timer_mode argument in the today() functions inside the expression, each time the chart object is refreshed (by opening the application, refreshing the page, moving between sheets etc.), the date returned will be for the current date, and the results will be refreshed accordingly.

 
 
 
 
 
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

 
 
2. Dimension

 
3. In Analytics Services :

 
A dimension is an entity used to categorize data in a chart. For example, the slices in a pie chart or the bars of a bar chart represent individual values in a dimension. Dimensions are often a single field with discrete values, but can also be calculated in an expression.

 
 Similar terms : Category, group

 
 See : Data grouping with dimensions 

 
3. In Data Integration :

 
A dimension is a dataset in a data mart that forms part of the star schema. Dimension datasets hold the descriptive information for all related fields that are included in the fact table’s records. A few common examples of dimension datasets are Customer and Product. Since the data in a dimension dataset is often denormalized, dimension datasets have a large number of columns. 

 
 See : Creating and managing data marts 

 
 
 
 
 
 
 
 
 
 


 
 
 
2.
