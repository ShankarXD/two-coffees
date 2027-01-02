"""Writes one story again as if the judge had sent it back. Nothing is saved or posted: python3 remake_test.py t501b"""
import os,sys
i=sys.argv[1]
if i[0]=='u': import insta   # the same order of imports as in the real run
import sendback
n=dict(tries=1,score=80,leaves='00:12, the middle explains instead of showing something new',commands=['Build the chain of questions: every 6 to 10 seconds an answer that opens the next, bigger question.','Make the turn at two thirds stronger and prepare it with a detail in the first ten seconds.','Replace the last line by one that changes the meaning of the first line.'],new={})
x=sendback.remake(i,n);print('RESULT',bool(x),len(sendback.town(i)[1].split()),'words with pictures')
