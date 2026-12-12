<!-- url: https://help.qlik.com/en-US/cloud-services/Subsystems/Hub/Content/Sense_Hub/Scripting/MappingFunctions/mapping-functions.htm -->
<!-- descargado: 2026-12-12 -->

# Mapping functions

- 

 


 -->
 
 
 Chat now 


 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 


 Mapping functions | Qlik Cloud Help 
 
 
 
 
 
 
 
 

 
 
 


 

 
 


 
 
 
 
 



 
 
 
 

 
 
 


 
 
 
 

 
 

 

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
 Mapping functions
 Last updated: 2026-12-11 
 
This section describes functions for handling mapping tables. A mapping table can be used to replace field values or field names during script execution.

 
Mapping functions can only be used in the data load script 

 

 Use the drop-down on each function to see a brief description and the syntax of each function. Click the function name in the syntax description for further details. 
 

 ApplyMap 
 
The ApplyMap script function is used 
 for mapping the output of an expression to a previously loaded mapping table.

 
 ApplyMap ('mapname', 
 expr [ 
 , defaultexpr ] )

 
 MapSubstring 
 
The MapSubstring script function is 
 used to map parts of any expression to a previously loaded mapping table. 
 The mapping is case sensitive and non-iterative, and substrings are mapped 
 from left to right.

 
 MapSubstring ('mapname', 
 expr)

 
 
 
 
2. Field

 
A field contains values, loaded from a data source. At a basic level, a field corresponds to a column in a table. Fields are used to create dimensions and measures in visualizations.

 
 See : Fields 

 
 
2. Load script

 
The load script is a sequence of statements that defines what data to load and how to link the different loaded tables. It can be generated with the Data manager , or with the Data load editor , where it also can be viewed and edited.

 
 Similar terms : Script

 
 See : Loading and transforming data with scripting 

 
 
 
 
 
 
 
 
 
 


 
 
 
2.
