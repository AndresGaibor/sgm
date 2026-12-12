<!-- url: https://help.qlik.com/en-US/cloud-services/Subsystems/Hub/Content/Sense_Hub/script/Let.htm -->
<!-- descargado: 2026-12-12 -->

# Let

- 

 


 -->
 
 
 Chat now 


 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 


 Let | Qlik Cloud Help 
 
 
 
 
 
 
 
 

 
 
 


 

 
 


 
 
 
 
 



 
 
 
 

 
 
 


 
 
 
 

 
 

 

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
 
- Script statements and keywords 
 
- Script regular statements 
 
 



 
 
 
 
1. 
 Let
 Last updated: 2026-12-11 
 
The let statement is a complement to the set 
 statement, used for defining script variables. 
 The let statement, in opposition 
 to the set statement, evaluates 
 the expression on the right side of the ' =' at script run time before it is assigned to 
 the variable. 

 
 Syntax:  

 
 Let   variablename = expression 

 

 

 Examples and results: 
 
 
 
 
 
 
 
 Example 
 Result 
 
 
 
 
 
 
Set x=3+4;

 
Let y=3+4;

 
z=$(y)+1;

 
 
 
 $(x) will 
 be evaluated as ' 3+4 '

 
 $(y) will 
 be evaluated as ' 7 '

 
 $(z) will 
 be evaluated as ' 8 '

 
Note the difference between the Set and Let statements. The Set statement assigns the string '3+4' to the variable whereas the Let statement evaluates the string and assigns 7 to the variable.

 
 
 
 
 Let T=now( 
 ); 
 
 $(T) will be given the value of the current 
 time.
 
 
 
 
 
 
2. Learn more
  
- Set 
- Working with variables in the data load editor 
 
 
 
 
 
2. Variable

 
A variable in Qlik Sense is a container storing a static value or a calculation, for example a numeric or alphanumeric value.

 
 See:   Using variables in expressions 

 
 
 
 
 
 
 
 
 
 


 
 
 
2.
