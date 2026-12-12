<!-- url: https://help.qlik.com/en-US/cloud-services/Subsystems/Hub/Content/Sense_Hub/ChartFunctions/GeneralNumericFunctions/general-numeric-functions-charts.htm -->
<!-- descargado: 2026-12-12 -->

# General numeric functions

- 

 


 -->
 
 
 Chat now 


 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 


 General numeric functions | Qlik Cloud Help 
 
 
 
 
 
 
 
 

 
 
 


 

 
 


 
 
 
 
 



 
 
 
 

 
 
 


 
 
 
 

 
 

 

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
 
 



 
 
 
 Expand/Collapse all 
1. 
 General numeric functions
 Last updated: 2026-12-11 
 
In these general numeric functions, the arguments are expressions where x 
should be interpreted as a real valued number. All functions can be used in both data load scripts and chart expressions.

 

 Use the drop-down on each function to see a brief description and the syntax of each function. Click the function name in the syntax description for further details. 
 

 bitcount 
 
 BitCount() returns how many bits in the binary equivalent of a decimal number are set to 1. That is, the function returns the number of set bits in integer_number , where integer_number is interpreted as a signed 
32-bit integer. 

 
 bitcount ( integer_number ) 
 

 
 div 
 
 Div() returns the integer part of the arithmetic division of the first argument by the second argument. Both parameters are interpreted as real numbers, that is, 
they do not have to be integers.

 
 div ( integer_number1, integer_number2 ) 
 

 
 fabs 
 
 Fabs() returns the absolute value of x . The result is a positive number.

 
 fabs ( x ) 
 

 
 fact 
 
 Fact() returns the factorial of a positive integer x .

 
 fact ( x ) 

 
 frac 
 
 Frac() returns the fraction part of x .

 
 frac ( x ) 

 
 sign 
 
 Sign() returns 1, 0 or -1 depending on whether x 
is a positive number, 0, or a negative number.

 
 sign ( x ) 
 

 
 
2. Combination and permutation functions

 combin 
 
 Combin() returns the number of combinations of q 
 elements that can be picked from a set of p items. As represented by the formula: Combin(p,q) = p! / q!(p-q)! The order in which the items are selected is insignificant.

 
 combin ( p, q ) 
 

 
 permut 
 
 Permut() returns the number of permutations of q elements that can be selected from a set of p items. As represented by the formula: Permut(p,q) = (p)! / (p - q)! The order in which the items are selected is significant.

 
 permut ( p, q ) 
 

 
 
2. Modulo functions

 fmod 
 
 fmod() is a generalized modulo function that returns the remainder part of the integer division of the first argument (the dividend) by the second argument (the divisor). The result is a real number. Both arguments are interpreted as real 
numbers, that is, they do not have to be integers.

 
 fmod ( a, b ) 
 

 
 mod 
 
 Mod() is a mathematical modulo function that returns the non-negative remainder of an integer division. The first argument is the dividend, the second argument is the divisor, Both arguments must be integer values.

 
 mod ( integer_number1, integer_number2 ) 
 

 
 
2. Parity functions

 even 
 
 Even() returns True (-1), if integer_number is an even integer or zero. It returns False (0), if integer_number is an odd 
integer, and NULL if integer_number is not 
an integer.

 
 even ( integer_number ) 
 

 
 odd 
 
 Odd() returns True (-1), if integer_number is an odd 
integer or zero. It returns False (0), if integer_number is an even integer, and NULL if integer_number is not 
an integer.

 
 odd ( integer_number ) 

 
 
2. Rounding functions

 ceil 
 
 Ceil() rounds up a number to the nearest multiple of the step shifted by the offset number. 

 
 ceil ( x[, step[, offset]] ) 
 

 
 floor 
 
 Floor() rounds down a number to the nearest multiple of the step shifted by the offset number. 

 
 floor ( x[, step[, offset]] ) 
 

 
 round 
 
 Round() returns the result of rounding a number up or down to the nearest multiple of step shifted by the offset number. 

 
 round ( x [ , step
 [ , offset ]] ) 
 

 
 
 
 
2. Fact

 
A fact table works with dimension tables. A fact table holds the data to be analyzed, and a dimension table stores data about the ways in which the data in the fact table can be analyzed. Thus, the fact table consists of two types of columns: primary key columns and measure columns. The primary key columns allows joins with dimension tables, and the measures columns contain the data that is being analyzed. For example, the Orders fact dataset will simply list that on such and such a day, a certain customer bought a quantity of a certain product whereas the related dimension datasets will provide more information about the customer, the product, and the region in which the transaction took place.

 
 See: Creating and managing data marts 

 
 
 
 
 
 
 
 
 
 


 
 
 
2.
