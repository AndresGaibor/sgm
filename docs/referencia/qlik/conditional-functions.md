<!-- url: https://help.qlik.com/en-US/cloud-services/Subsystems/Hub/Content/Sense_Hub/Scripting/ConditionalFunctions/conditional-functions.htm -->
<!-- descargado: 2026-12-12 -->

# Conditional functions

- 

 


 -->
 
 
 Chat now 


 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 


 Conditional functions | Qlik Cloud Help 
 
 
 
 
 
 
 
 

 
 
 


 

 
 


 
 
 
 
 



 
 
 
 

 
 
 


 
 
 
 

 
 

 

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
 Conditional functions
 Last updated: 2026-12-11 
 
The conditional functions all evaluate a condition and then return different answers depending on the condition value. The functions can be used in the data load script and in chart expressions.

 

 Use the drop-down on each function to see a brief description and the syntax of each function. Click the function name in the syntax description for further details. 
 

 alt 
 
The alt function returns the 
 first of the parameters that has a valid number representation. If no 
 such match is found, the last parameter will be returned. Any number of 
 parameters can be used.

 
 alt ( expr1[ , expr2 
 , expr3 , ...] 
 , else ) 
 

 
 class 
 
The class function assigns the first parameter to a class interval.
 The result is a dual value with a<=x<b as the textual value, where a and b are the upper and lower 
 limits of the bin, and the lower bound as numeric value. 

 
 class ( expression, interval [ , label [ , offset ]] ) 
 

 
 coalesce 
 

 The coalesce function returns the first of the parameters that has a valid non-NULL representation. Any number of parameters can be used.
 

 
 coalesce ( expr1[ , expr2 
 , expr3 , ...] ) 
 

 
 if 
 
The if function returns a value depending on whether the condition provided with the function evaluates as True or False .

 
 if ( condition , then , else ) 
 

 
 match 
 
The match function compares the first parameter with all the following ones and returns the numeric location of the expressions that match. The comparison is case sensitive.

 
 match ( str, expr1 
 [ , expr2,...exprN ] ) 
 

 
 mixmatch 
 
The mixmatch function compares the first parameter with all the following ones and returns the numeric location of the expressions that match. The comparison is case insensitive and insensitive to the Japanese Hiragana and Katakana character systems.

 
 mixmatch ( str, expr1 
 [ , expr2,...exprN ] ) 
 

 
 pick 
 
The pick function returns the n :th expression 
 in the list. 

 
 pick ( n, expr1[ , expr2,...exprN] ) 
 

 
 wildmatch 
 
The wildmatch function compares the first parameter with all the following ones and returns the number of the expression that matches. It permits the use of wildcard characters 
 ( * and ? ) 
 in the comparison strings. * matches any sequence of characters. ? matches any single character. The comparison is case insensitive and insensitive to the Japanese Hiragana and Katakana character systems.

 
 wildmatch ( str, expr1 [ , expr2,...exprN ] ) 
 

 
 
 
 
2. Load script

 
The load script is a sequence of statements that defines what data to load and how to link the different loaded tables. It can be generated with the Data manager , or with the Data load editor , where it also can be viewed and edited.

 
 Similar terms : Script

 
 See : Loading and transforming data with scripting 

 
 
 
 
 
 
 
 
 
 


 
 
 
2.
