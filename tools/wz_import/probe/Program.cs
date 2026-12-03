using System.Text;

// PE 检查: 导出表 + AES S-box 特征搜索 + 关键字节搜索
var path = args.Length > 0 ? args[0] : @"E:\AI_MapleStory\TaleryMS\ZLZ.dll";
var d = File.ReadAllBytes(path);
Console.WriteLine($"file: {path} size: {d.Length}");

int e_lfanew = BitConverter.ToInt32(d, 0x3C);
int peSig = BitConverter.ToInt32(d, e_lfanew);
Console.WriteLine($"e_lfanew=0x{e_lfanew:X} sig=0x{peSig:X8}");
int optOff = e_lfanew + 24;
int magic = BitConverter.ToUInt16(d, optOff); // 0x10B=PE32, 0x20B=PE32+
Console.WriteLine($"PE magic=0x{magic:X}");
int numRvaSizes = magic == 0x10B ? 0x60 : 0x70;
int expDirRva = BitConverter.ToInt32(d, optOff + numRvaSizes);
int expDirSize = BitConverter.ToInt32(d, optOff + numRvaSizes + 4);
Console.WriteLine($"export dir RVA=0x{expDirRva:X} size={expDirSize}");

// RVA->文件偏移: 遍历节表
int secCount = BitConverter.ToUInt16(d, e_lfanew + 6);
int secOff = optOff + BitConverter.ToUInt16(d, e_lfanew + 20);
long RvaToOff(int rva)
{
    for (int i = 0; i < secCount; i++)
    {
        int s = secOff + i * 40;
        int va = BitConverter.ToInt32(d, s + 12);
        int vs = BitConverter.ToInt32(d, s + 8);
        int raw = BitConverter.ToInt32(d, s + 20);
        if (rva >= va && rva < va + vs) return raw + (rva - va);
    }
    return -1;
}

long expOff = RvaToOff(expDirRva);
int numNames = BitConverter.ToInt32(d, (int)expOff + 24);
int addrNamesRva = BitConverter.ToInt32(d, (int)expOff + 32);
int addrFuncsRva = BitConverter.ToInt32(d, (int)expOff + 28);
int addrOrdRva = BitConverter.ToInt32(d, (int)expOff + 36);
Console.WriteLine($"导出函数数: {numNames}");
for (int i = 0; i < numNames; i++)
{
    long namePtrOff = RvaToOff(BitConverter.ToInt32(d, (int)RvaToOff(addrNamesRva) + i * 4));
    long funcIdxOff = RvaToOff(addrOrdRva) + i * 2;
    int funcIdx = BitConverter.ToUInt16(d, (int)funcIdxOff);
    int funcRva = BitConverter.ToInt32(d, (int)RvaToOff(addrFuncsRva) + funcIdx * 4);
    string name = "";
    for (int j = 0; d[namePtrOff + j] != 0; j++) name += (char)d[namePtrOff + j];
    Console.WriteLine($"  #{i} ord={funcIdx} rva=0x{funcRva:X} off=0x{RvaToOff(funcRva):X}  {name}");
}

// AES S-box 特征
byte[] sbox = { 0x63, 0x7C, 0x77, 0x7B, 0xF2, 0x6B, 0x6F, 0xC5, 0x30, 0x01, 0x67, 0x2B, 0xFE, 0xD7, 0xAB, 0x76 };
Console.WriteLine($"AES S-box 命中: " + string.Join(",", Find(d, sbox).Take(5)));
// Rcon
byte[] rcon = { 0x01, 0x00, 0x00, 0x00, 0x02, 0x00, 0x00, 0x00, 0x04, 0x00, 0x00, 0x00 };
Console.WriteLine($"AES Rcon 命中: " + string.Join(",", Find(d, rcon).Take(5)));
// 版本哈希常量
byte[] vhash = { 0x28, 0xB5, 0x2F, 0xFD };
Console.WriteLine($"版本哈希字节 命中: " + string.Join(",", Find(d, vhash).Take(10)));
byte[] e9 = { 0xB9, 0x7D, 0x63, 0xE9 };
Console.WriteLine($"E9637DB9 LE 命中: " + string.Join(",", Find(d, e9).Take(10)));

IEnumerable<int> Find(byte[] hay, byte[] needle)
{
    for (int i = 0; i <= hay.Length - needle.Length; i++)
    {
        bool ok = true;
        for (int j = 0; j < needle.Length; j++)
            if (hay[i + j] != needle[j]) { ok = false; break; }
        if (ok) yield return i;
    }
}
