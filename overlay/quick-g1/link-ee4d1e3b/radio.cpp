#include <unitree/robot/channel/channel_subscriber.hpp>
#include <unitree/idl/hg/LowState_.hpp>
#include <atomic>
#include <thread>
#include <cstdio>
#include <chrono>
#include <cmath>
std::atomic<unsigned> count{0};
void sample(const void* msg){
 auto &r=*static_cast<const unitree_hg::msg::dds_::LowState_*>(msg);
 auto now=std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count();
 auto n=++count;


 static unsigned last=0;
 static unsigned prev=0;
 static unsigned generation=0;
 auto& b=r.wireless_remote();
 unsigned k=(b[0]==0x55 && b[1]==0x51)?(b[2]+256*b[3]):65536;
 if(k!=prev){++generation;prev=k;}
 else if(n-last<15)return;
 last=n;
 if(auto f=fopen("radio.tmp","wb")){
   fwrite(&now,8,1,f);
   fwrite(&generation,4,1,f);
   auto tick=r.tick(); fwrite(&tick,4,1,f);
   fwrite(b.data(),1,40,f);
   fclose(f);
   rename("radio.tmp","radio.bin");
 }
}
int main(){
 unitree::robot::ChannelFactory::Instance()->Init(0,"eth0");
 unitree::robot::ChannelSubscriber<unitree_hg::msg::dds_::LowState_> sub("rt/lowstate");
 sub.InitChannel(sample,1);
 for(;;) std::this_thread::sleep_for(std::chrono::seconds(5));
}
