#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <stdbool.h>

void confuse_1(int a) { a = a * 42; a /= 7; }
int confuse_2(int x, int y) { return x ^ y ^ 0x55; }
char *useless_rot13(const char *s) {
    char *r = malloc(strlen(s)+1);
    for(size_t i=0;i<strlen(s);i++){
        char c=s[i];
        if(('a'<=c&&c<='m')||('A'<=c&&c<='M')) r[i]=c+13;
        else if(('n'<=c&&c<='z')||('N'<=c&&c<='Z')) r[i]=c-13;
        else r[i]=c;
    }
    r[strlen(s)]='\0';
    return r;
}

void xor_encrypt(uint8_t *data, size_t len, const char *key) {
    size_t key_len = strlen(key);
    for(size_t i=0;i<len;i++) data[i] ^= key[i % key_len];
}

static const char b64chars[]="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
char *base64_encode(const uint8_t *data, size_t len) {
    size_t olen = 4*((len+2)/3);
    char *out = malloc(olen+1); size_t j=0;
    for(size_t i=0;i<len;) {
        uint32_t a=i<len?data[i++]:0;
        uint32_t b=i<len?data[i++]:0;
        uint32_t c=i<len?data[i++]:0;
        uint32_t t=(a<<16)|(b<<8)|c;
        out[j++]=b64chars[(t>>18)&0x3F];
        out[j++]=b64chars[(t>>12)&0x3F];
        out[j++]=b64chars[(t>>6)&0x3F];
        out[j++]=b64chars[t&0x3F];
    }
    for(size_t i=0;i<4-(len%3==0?4:len%3);i++) out[olen-1-i]='=';
    out[olen]='\0';
    return out;
}


void shift_right(uint8_t *data, size_t len, int s) {
    uint8_t *tmp = malloc(len);
    memcpy(tmp,data,len);
    for(size_t i=0;i<len;i++) data[(i+s)%len]=tmp[i];
    free(tmp);
}
void shift_left(uint8_t *data, size_t len, int s) {
    uint8_t *tmp = malloc(len);
    memcpy(tmp,data,len);
    for(size_t i=0;i<len;i++) data[i]=tmp[(i+s)%len];
    free(tmp);
}

int main() {
    int inp;
    printf("Enter secret number: ");
    scanf("%d",&inp);

   
    if(inp!=0x1337) {
        printf("INTR0VERT{NOT_THAT_I_WAS_JOKING}\n");
        return 0;
    }

    const uint8_t enc_flag[] = {
        0x26,0x2C,0x32,0x27,0x43,0x35,0x24,0x26,0x3D,0x14,0x26,0x3B,0x36,0x36,
        0x4F,0x5C,0x4C,0x58,0x46,0x47,0x5D,0x5A,0x56,0x4C,0x50,0x44,0x5D,0x5B,
        0x52,0x4E,0x5C,0x5F,0x5E,0x5E,0x1F
    };
    const size_t flag_len = sizeof(enc_flag);
    const char *xor_key1="obfuscation";
    const char *xor_key2="we_were_joking";

    uint8_t *buf = malloc(flag_len);
    memcpy(buf,enc_flag,flag_len);

    xor_encrypt(buf,flag_len,xor_key1);
    shift_right(buf,flag_len,3);
    xor_encrypt(buf,flag_len,xor_key2);

    char *b64 = base64_encode(buf,flag_len);
    free(buf);

    confuse_1(42);
    confuse_2(12,34);
    char *r = useless_rot13("fake");
    free(r);

    printf("%s\n",b64);
    free(b64);

    return 0;
}
