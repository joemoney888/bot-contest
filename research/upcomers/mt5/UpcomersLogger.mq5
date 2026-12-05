//+------------------------------------------------------------------+
//| UpcomersLogger.mq5  (research only: reads data, places NO orders) |
//| 1) On start writes upcomers_specs_full.csv (every symbol, every   |
//|    folder: specs, margin, swap, sessions, trade modes).           |
//| 2) Every InpSeconds appends bid/ask/spread to upcomers_spreads.csv|
//| Files are in: File > Open Data Folder > MQL5 > Files              |
//| No account number or password is written.                         |
//+------------------------------------------------------------------+
#property strict
#property version "1.00"

input int    InpSeconds   = 60;     // logging interval (seconds)
input bool   InpLogAll    = false;  // true = log every symbol, false = only names below
input string InpExtra     = "XAUUSD,XAGUSD"; // extra symbols to log besides ".c" ones

string SpecFile   = "upcomers_specs_full.csv";
string SpreadFile = "upcomers_spreads.csv";
string g_log[];

string Clean(string s){ StringReplace(s,",",";"); StringReplace(s,"\r"," "); StringReplace(s,"\n"," "); return s; }

string Sessions(string sym){
  string out="";
  string dn[7]={"Sun","Mon","Tue","Wed","Thu","Fri","Sat"};
  for(int d=0; d<7; d++){
    for(int i=0; i<10; i++){
      datetime f,t;
      if(!SymbolInfoSessionTrade(sym,(ENUM_DAY_OF_WEEK)d,i,f,t)) break;
      MqlDateTime a,b; TimeToStruct(f,a); TimeToStruct(t,b);
      out+=StringFormat("%s %02d:%02d-%02d:%02d|",dn[d],a.hour,a.min,b.hour,b.min);
    }
  }
  return out;
}

bool WantLog(string sym){
  if(InpLogAll) return true;
  if(StringFind(sym,".c")>=0) return true;
  string parts[]; int n=StringSplit(InpExtra,',',parts);
  for(int i=0;i<n;i++){ StringTrimLeft(parts[i]); StringTrimRight(parts[i]); if(parts[i]==sym) return true; }
  return false;
}

void WriteSpecs(){
  int h=FileOpen(SpecFile,FILE_WRITE|FILE_CSV|FILE_ANSI|FILE_SHARE_READ,',');
  if(h==INVALID_HANDLE){ Print("cannot open ",SpecFile," err ",GetLastError()); return; }
  datetime srv=TimeTradeServer(), gmt=TimeGMT();
  FileWrite(h,"#export_server_time",TimeToString(srv,TIME_DATE|TIME_SECONDS),"gmt",TimeToString(gmt,TIME_DATE|TIME_SECONDS),
            "server_minus_gmt_hours",(double)(srv-gmt)/3600.0,
            "company",Clean(AccountInfoString(ACCOUNT_COMPANY)),"server",Clean(AccountInfoString(ACCOUNT_SERVER)),
            "leverage",AccountInfoInteger(ACCOUNT_LEVERAGE),"currency",AccountInfoString(ACCOUNT_CURRENCY));
  FileWrite(h,"symbol","path","description","digits","contract_size","tick_size","tick_value","vol_min","vol_max","vol_step",
            "stops_level","freeze_level","spread_points","spread_float","bid","ask","tick_time",
            "swap_mode","swap_long","swap_short","swap_rollover3days","trade_mode","trade_exemode","calc_mode",
            "margin_initial","margin_maintenance","margin_hedged","filling_mode","order_mode","expiration_mode",
            "currency_base","currency_profit","currency_margin","sessions_trade_server_time");
  int total=SymbolsTotal(false);
  for(int i=0;i<total;i++){
    string s=SymbolName(i,false);
    if(WantLog(s)) SymbolSelect(s,true);   // only subscribe to logged symbols (server has 1799)
    FileWrite(h,s,Clean(SymbolInfoString(s,SYMBOL_PATH)),Clean(SymbolInfoString(s,SYMBOL_DESCRIPTION)),
      (int)SymbolInfoInteger(s,SYMBOL_DIGITS),SymbolInfoDouble(s,SYMBOL_TRADE_CONTRACT_SIZE),
      SymbolInfoDouble(s,SYMBOL_TRADE_TICK_SIZE),SymbolInfoDouble(s,SYMBOL_TRADE_TICK_VALUE),
      SymbolInfoDouble(s,SYMBOL_VOLUME_MIN),SymbolInfoDouble(s,SYMBOL_VOLUME_MAX),SymbolInfoDouble(s,SYMBOL_VOLUME_STEP),
      (int)SymbolInfoInteger(s,SYMBOL_TRADE_STOPS_LEVEL),(int)SymbolInfoInteger(s,SYMBOL_TRADE_FREEZE_LEVEL),
      (int)SymbolInfoInteger(s,SYMBOL_SPREAD),(int)SymbolInfoInteger(s,SYMBOL_SPREAD_FLOAT),
      SymbolInfoDouble(s,SYMBOL_BID),SymbolInfoDouble(s,SYMBOL_ASK),
      TimeToString((datetime)SymbolInfoInteger(s,SYMBOL_TIME),TIME_DATE|TIME_SECONDS),
      (int)SymbolInfoInteger(s,SYMBOL_SWAP_MODE),SymbolInfoDouble(s,SYMBOL_SWAP_LONG),SymbolInfoDouble(s,SYMBOL_SWAP_SHORT),
      (int)SymbolInfoInteger(s,SYMBOL_SWAP_ROLLOVER3DAYS),(int)SymbolInfoInteger(s,SYMBOL_TRADE_MODE),
      (int)SymbolInfoInteger(s,SYMBOL_TRADE_EXEMODE),(int)SymbolInfoInteger(s,SYMBOL_TRADE_CALC_MODE),
      SymbolInfoDouble(s,SYMBOL_MARGIN_INITIAL),SymbolInfoDouble(s,SYMBOL_MARGIN_MAINTENANCE),SymbolInfoDouble(s,SYMBOL_MARGIN_HEDGED),
      (int)SymbolInfoInteger(s,SYMBOL_FILLING_MODE),(int)SymbolInfoInteger(s,SYMBOL_ORDER_MODE),(int)SymbolInfoInteger(s,SYMBOL_EXPIRATION_MODE),
      SymbolInfoString(s,SYMBOL_CURRENCY_BASE),SymbolInfoString(s,SYMBOL_CURRENCY_PROFIT),SymbolInfoString(s,SYMBOL_CURRENCY_MARGIN),
      Sessions(s));
  }
  FileClose(h);
  PrintFormat("specs written: %d symbols to %s",total,SpecFile);
}

void BuildLogList(){
  ArrayResize(g_log,0);
  int total=SymbolsTotal(false);
  for(int i=0;i<total;i++){
    string s=SymbolName(i,false);
    if(WantLog(s)){ SymbolSelect(s,true); int n=ArraySize(g_log); ArrayResize(g_log,n+1); g_log[n]=s; }
  }
  PrintFormat("logging %d symbols every %d s",ArraySize(g_log),InpSeconds);
}

void LogSpreads(){
  int h=FileOpen(SpreadFile,FILE_READ|FILE_WRITE|FILE_CSV|FILE_ANSI|FILE_SHARE_READ,',');
  if(h==INVALID_HANDLE){ Print("cannot open ",SpreadFile," err ",GetLastError()); return; }
  if(FileSize(h)==0) FileWrite(h,"server_time","gmt","symbol","bid","ask","spread_points","tick_time","tick_age_s");
  FileSeek(h,0,SEEK_END);
  datetime srv=TimeTradeServer(), gmt=TimeGMT();
  for(int i=0;i<ArraySize(g_log);i++){
    string s=g_log[i];
    datetime tt=(datetime)SymbolInfoInteger(s,SYMBOL_TIME);
    FileWrite(h,TimeToString(srv,TIME_DATE|TIME_SECONDS),TimeToString(gmt,TIME_DATE|TIME_SECONDS),s,
      DoubleToString(SymbolInfoDouble(s,SYMBOL_BID),(int)SymbolInfoInteger(s,SYMBOL_DIGITS)),
      DoubleToString(SymbolInfoDouble(s,SYMBOL_ASK),(int)SymbolInfoInteger(s,SYMBOL_DIGITS)),
      (int)SymbolInfoInteger(s,SYMBOL_SPREAD),TimeToString(tt,TIME_DATE|TIME_SECONDS),(long)(srv-tt));
  }
  FileClose(h);
}

int OnInit(){
  WriteSpecs();
  BuildLogList();
  EventSetTimer(InpSeconds);
  LogSpreads();
  return INIT_SUCCEEDED;
}
void OnDeinit(const int reason){ EventKillTimer(); }
void OnTimer(){ LogSpreads(); }
void OnTick(){}
