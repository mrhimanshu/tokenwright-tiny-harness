void sgemm(int n, const float* A, const float* B, float* C){
  for(int i=0;i<n*n;i++) C[i]=0;
  for(int i=0;i<n;i++) for(int k=0;k<n;k++){ float a=A[i*n+k]; for(int j=0;j<n;j++) C[i*n+j]+=a*B[k*n+j]; }
}
