<!-- url: https://help.qlik.com/en-US/cloud-services/Subsystems/Hub/Content/Sense_Hub/Scripting/MathematicalFunctions/mathematical-functions.htm -->
<!-- descargado: 2026-12-12 -->

# Mathematical functions

- 

 


 -->
 
 
 Chat now 


 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 


 Mathematical functions | Qlik Cloud Help 
 
 
 
 
 
 
 
 

 
 
 


 

 
 


 
 
 
 
 



 
 
 
 

 
 
 


 
 
 
 

 
 

 

 Skip to main content 

 

 
 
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
 
 



 
 
 
 Expand/Collapse all 
1. 
 Mathematical functions
 Last updated: 2026-12-11 
 
This section describes functions for mathematical constants and Boolean values. These functions do not have any parameters, but the parentheses are still 
 required. 

 
All functions can be used in both the data load script and in chart expressions.

 e 
 
The function returns the base of the natural logarithms, e ( 
 2.71828...).

 
 e( ) 
 

 
 false 
 
The function returns a dual value with text value 'False' 
 and numeric value 0, which can be used as logical false in expressions.

 
 false( 
 ) 
 

 
 pi 
 
The function returns the value of π (3.14159...). 

 
 pi( 
 ) 
 

 
 rand 
 
The function returns a random number between 0 and 1. This can be used to create sample data.

 
 rand( 
 ) 
 

 
 Example:  

 
This example script creates a table of 1000 records with randomly selected upper case characters, that is, characters in the range 65 to 91 (65+26).

 Load
 Chr( Floor(rand() * 26) + 65) as UCaseChar,
 RecNo() as ID
 Autogenerate 1000; 
 
 true 
 
The function returns a dual value with text value 'True' 
 and numeric value -1, which can be used as logical true in expressions.

 
 true( 
 ) 
 

 
 
 
 
2. Load script

 
The load script is a sequence of statements that defines what data to load and how to link the different loaded tables. It can be generated with the Data manager , or with the Data load editor , where it also can be viewed and edited.

 
 Similar terms : Script

 
 See : Loading and transforming data with scripting 

 
 
 
 
 
 
 
 
 
 


 
 
 
2.
